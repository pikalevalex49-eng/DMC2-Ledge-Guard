"""Build native ledge barriers in a copy of the HD Collection room collision archive."""
import math
import shutil
import struct
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

U64 = struct.Struct("<Q")
TRI = struct.Struct("<I13f")
END = (1 << 64) - 1
HEIGHT = 135
STEP_DOWN = 120
INSET = 3
PROBE_DISTANCES = (4, 16, 32)
SILL_DEPTH = 215

# Three static floor edges meet the moving cabin in Mission 12.
# Rounded native endpoints distinguish this landing from surrounding ledges.
LIFT_FRONT = (36850, -17863, 8921)
LIFT_FAR = (36850, -17863, 9371)
LIFT_EDGES = {
    tuple(sorted(edge)) for edge in (
        (LIFT_FRONT, LIFT_FAR),
        (LIFT_FRONT, (37100, -17863, 8921)),
        (LIFT_FAR, (37100, -17863, 9371)),
    )
}


class Grid:
    def __init__(self, blob):
        assert blob[:4] == b"HITS"
        self.sx, self.sz, self.w, self.h, self.x, self.z = struct.unpack_from("<6i", blob, 8)
        grid, faces = struct.unpack_from("<QQ", blob, 32)
        assert grid == 40 and len(blob) == struct.unpack_from("<I", blob, 4)[0] + 8 + (faces-grid)//2
        self.triangles = list(TRI.iter_unpack(blob[8+faces:]))
        self.cells = {}
        for i in range(self.w*self.h):
            p = 8 + U64.unpack_from(blob, 8+grid+8*i)[0]
            cell = []
            while True:
                v = U64.unpack_from(blob, p)[0]
                p += 8
                if v == END:
                    break
                assert v % TRI.size == 0 and v//TRI.size < len(self.triangles)
                cell.append(v//TRI.size)
            self.cells[divmod(i, self.h)] = cell

    def index(self, x, z):
        return math.floor((x-self.x)/self.sx), math.floor((z-self.z)/self.sz)

    def has_floor(self, x, y, z, *, overhead=False):
        for i in self.cells.get(self.index(x,z), ()):
            t = self.triangles[i]
            if (t[11] > -0.25 if overhead else t[11] < 0.45):
                continue
            ax,ay,az,bx,by,bz,cx,cy,cz = t[1:10]
            u,v = bx-ax,bz-az
            s,r = cx-ax,cz-az
            det = u*r-v*s
            if abs(det) < 0.001:
                continue
            k = ((x-ax)*r-(z-az)*s)/det
            l = (u*(z-az)-v*(x-ax))/det
            if k >= -1e-6 and l >= -1e-6 and k+l <= 1.000001:
                surface = ay+k*(by-ay)+l*(cy-ay)
                if (0 < surface-y < 400 if overhead else abs(surface-y) <= STEP_DOWN):
                    return True
        return False

    def add_wall(self, a, b):
        dx,dz = b[0]-a[0], b[2]-a[2]
        length = math.hypot(dx,dz)
        nx,nz = dz/length,-dx/length
        plane = -nx*a[0]-nz*a[2]
        top_a = (a[0],a[1]+HEIGHT,a[2])
        top_b = (b[0],b[1]+HEIGHT,b[2])
        low_a, low_b = a, b
        first = len(self.triangles)
        for vertices in ((low_a,top_b,low_b),(low_a,top_a,top_b)):
            self.triangles.append((0,*vertices[0],*vertices[1],*vertices[2],nx,0,nz,plane))
        # Native grid uses X-major order. Include neighbouring cells near the edge
        # so a player's collision radius can meet the wall before its centre crosses.
        ix,iz = self.index(min(a[0],b[0])-80,min(a[2],b[2])-80)
        jx,jz = self.index(max(a[0],b[0])+80,max(a[2],b[2])+80)
        for x in range(ix,jx+1):
            for z in range(iz,jz+1):
                self.cells.setdefault((x,z),[]).extend((first,first+1))

    def pack(self):
        xmin = min(0,min(i for i,j in self.cells))
        zmin = min(0,min(j for i,j in self.cells))
        w = max(i for i,j in self.cells)-xmin+1
        h = max(j for i,j in self.cells)-zmin+1
        pointers = bytearray()
        lists = bytearray()
        start = 40+8*w*h
        for i in range(xmin,xmin+w):
            for j in range(zmin,zmin+h):
                pointers.extend(U64.pack(start+len(lists)))
                for v in self.cells.get((i,j),()):
                    lists.extend(U64.pack(v*TRI.size))
                lists.extend(U64.pack(END))
        triangles = b"".join(TRI.pack(*v) for v in self.triangles)
        count = len(lists)+len(pointers)
        legacy_size = 40+count//2+len(triangles)
        return (struct.pack("<4sI6iQQ",b"HITS",legacy_size,self.sx,self.sz,w,h,
                            self.x+xmin*self.sx,self.z+zmin*self.sz,40,40+count)
                + pointers + lists + triangles)


PIPE_ROOM = "st03_007.hdt"
PIPE_MATERIAL = 775


def widen_pipe(floor, name):
    """Widen the continuous spiral ribbon, keeping the height of every cross-section."""
    ids = [i for i,t in enumerate(floor.triangles) if t[0] == PIPE_MATERIAL]
    assert len(ids) == (72 if name == PIPE_ROOM else 82)
    expanded = {}
    for i in ids:
        t = floor.triangles[i]
        a,b,c = (t[j:j+3] for j in (1,4,7))
        for u,v in ((a,b),(b,c),(c,a)):
            width = math.hypot(u[0]-v[0],u[2]-v[2])
            if abs(u[1]-v[1]) < 0.1 and 45 < width < 80:
                # Coordinates shared by adjacent triangles map to exactly the same point.
                for p,q in ((u,v),(v,u)):
                    expanded[p] = (p[0]+56*(p[0]-q[0])/width,p[1],p[2]+56*(p[2]-q[2])/width)
    ends = set()
    for i in ids:
        t = floor.triangles[i]
        a,b,c = (expanded[t[j:j+3]] for j in (1,4,7))
        u = tuple(b[k]-a[k] for k in range(3))
        v = tuple(c[k]-a[k] for k in range(3))
        normal = (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        size = math.hypot(*normal)
        normal = tuple(q/size for q in normal)
        assert normal[1] > 0.85
        floor.triangles[i] = (t[0],*a,*b,*c,*normal,-sum(q*r for q,r in zip(normal,a)))
        # Leave the entry and exit sections open for jumping on from either side.
        upper_end = (min(p[0] for p in (a,b,c)) <= 5701 if name == PIPE_ROOM else min(p[2] for p in (a,b,c)) < 924)
        if upper_end or max(p[0] for p in (a,b,c)) >= 8399:
            ends.add(i)
        ix,iz = floor.index(min(p[0] for p in (a,b,c))-1,min(p[2] for p in (a,b,c))-1)
        jx,jz = floor.index(max(p[0] for p in (a,b,c))+1,max(p[2] for p in (a,b,c))+1)
        for x in range(ix,jx+1):
            for z in range(iz,jz+1):
                cell = floor.cells.setdefault((x,z),[])
                if i not in cell:
                    cell.append(i)
    return ends


WALKWAYS = {127,175,176,177,178}


def narrow_islands(edges):
    """Find connected walkable patches that fit inside a narrow horizontal strip."""
    links = defaultdict(set)
    points = defaultdict(set)
    for group in edges.values():
        ids = [row[3] for row in group]
        for a,b,_,i in group:
            links[i].update(ids)
            points[i].update(((a[0],a[2]),(b[0],b[2])))
    remaining = set(points)
    narrow = set()
    while remaining:
        seed = remaining.pop()
        queue = [seed]
        component = {seed}
        while queue:
            neighbours = remaining.intersection(links[queue.pop()])
            remaining.difference_update(neighbours)
            component.update(neighbours)
            queue.extend(neighbours)
        vertices = sorted(set.union(*(points[i] for i in component)))
        # A convex polygon's minimum width is perpendicular to a hull edge.
        def half(seq):
            hull = []
            for p in seq:
                while len(hull)>=2:
                    a,b = hull[-2:]
                    if (b[0]-a[0])*(p[1]-a[1]) > (b[1]-a[1])*(p[0]-a[0]):
                        break
                    hull.pop()
                hull.append(p)
            return hull
        hull = half(vertices)[:-1]+half(reversed(vertices))[:-1]
        for a,b in zip(hull,hull[1:]+hull[:1]):
            dx,dz = b[0]-a[0],b[1]-a[1]
            depth = max((x-a[0])*(-dz)+(z-a[1])*dx for x,z in hull)
            if depth <= SILL_DEPTH*math.hypot(dx,dz):
                narrow.update(component)
                break
    return narrow


def wall_behind(grid, x,y,z,nx,nz):
    """Intersect the inward clearance ray with native walls at torso height."""
    y += 75
    cells = {grid.index(x+d*nx,z+d*nz) for d in (0,SILL_DEPTH)}
    xs,zs = zip(*cells)
    ids = set()
    for cx in range(min(xs),max(xs)+1):
        for cz in range(min(zs),max(zs)+1):
            ids.update(grid.cells.get((cx,cz),()))
    for i in ids:
        t = grid.triangles[i]
        denom = nx*t[10]+nz*t[12]
        if abs(denom)<0.1:
            continue
        distance = -(x*t[10]+y*t[11]+z*t[12]+t[13])/denom
        if not 0 <= distance <= SILL_DEPTH:
            continue
        # Project onto the vertical plane with the strongest normal component.
        axis = 3 if abs(t[10])>abs(t[12]) else 1
        p = z+distance*nz if axis==3 else x+distance*nx
        a,b,c = ((t[j+axis],t[j+2]) for j in (0,3,6))
        signs = [(v[0]-u[0])*(y-u[1])-(v[1]-u[1])*(p-u[0])
                 for u,v in ((a,b),(b,c),(c,a))]
        if min(signs)>=-0.01 or max(signs)<=0.01:
            return True
    return False


def widen_walkways(floor):
    for i in sorted(WALKWAYS):
        t = floor.triangles[i]
        points = []
        middle = 4505 if i in (127,175,176) else 3700
        for j in (1,4,7):
            x,y,z = t[j:j+3]
            assert 40 < abs(x-middle) < 60 and abs(y+2050)<0.01
            points.extend((x+math.copysign(28,x-middle),y,z))
        # The surfaces are level to less than one thousandth of a game unit.
        points[1::3] = [-2050.0]*3
        floor.triangles[i] = (t[0],*points,0.0,1.0,0.0,2050.0)
        ix,iz = floor.index(min(points[::3])-1,min(points[2::3])-1)
        jx,jz = floor.index(max(points[::3])+1,max(points[2::3])+1)
        for cx in range(ix,jx+1):
            for cz in range(iz,jz+1):
                cell = floor.cells.setdefault((cx,cz),[])
                if i not in cell:
                    cell.append(i)


def build_room(data, name=None):
    assert data[:4] == b"MOMO" and struct.unpack_from("<I",data,8)[0] == 3
    floor_pos, ceiling_pos, wall_pos = (U64.unpack_from(data,16+16*j)[0] for j in range(3))
    if not any((floor_pos,ceiling_pos,wall_pos)):
        return data,0
    floor = Grid(data[floor_pos:ceiling_pos])
    walls = Grid(data[wall_pos:])
    native_walls = Grid(data[wall_pos:])
    ceiling = Grid(data[ceiling_pos:wall_pos])
    pipe_room = name in (PIPE_ROOM,"st03_000.hdt")
    walkway_room = name == "st03_008.hdt"
    pipe_ends = widen_pipe(floor,name) if pipe_room else set()
    if walkway_room:
        widen_walkways(floor)
    edges = defaultdict(list)
    for i,t in enumerate(floor.triangles):
        if t[11] < 0.45:
            continue
        a,b,c = t[1:4],t[4:7],t[7:10]
        if (b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]) < 0:
            b,c = c,b
        for p,q,opposite in ((a,b,c),(b,c,a),(c,a,b)):
            edges[tuple(sorted((p,q)))].append((p,q,opposite,i))
    sills = narrow_islands(edges)
    count = 0
    for group in edges.values():
        if len(group) != 1:
            continue
        a,b,opposite,i = group[0]
        if name == "st05_009.hdt":
            endpoints = tuple(sorted(tuple(map(round, point)) for point in (a, b)))
            if endpoints in LIFT_EDGES:
                continue
        widened = (pipe_room and floor.triangles[i][0]==PIPE_MATERIAL) or (walkway_room and i in WALKWAYS)
        if i in sills and not widened:
            continue
        if i in pipe_ends or (walkway_room and i in WALKWAYS and abs(a[2]-b[2]) < 1):
            continue
        dx,dy,dz = (b[i]-a[i] for i in range(3))
        length = math.hypot(dx,dz)
        if length < 1:
            continue
        nx,nz = dz/length,-dx/length
        # A sloping lip narrower than a doorway can be a scripted drop into
        # another part of the room. Keep the downhill exit and its cheek edges open.
        face = floor.triangles[i]
        ramp_exit = (length <= 400 and face[11] < 0.995 and
                     face[10]*nx + face[12]*nz < -0.05)
        altitude = (opposite[0]-a[0])*nx + (opposite[2]-a[2])*nz
        if altitude <= 0.001:
            continue
        # Intersect the inward parallel with this floor triangle. Both ends
        # and the full wall footprint then lie on the walkable face, even on slopes.
        blend = min(INSET/altitude, 0.25)
        inset_a = tuple(a[i]+blend*(opposite[i]-a[i]) for i in range(3))
        inset_b = tuple(b[i]+blend*(opposite[i]-b[i]) for i in range(3))
        def point(u):
            return (a[0]+u*dx,a[1]+u*dy,a[2]+u*dz)
        def wall_point(u):
            # Clip the along-edge projection as well: an acute corner can
            # move the inset segment sideways relative to its original span.
            along = ((inset_a[0]-a[0])*dx + (inset_a[2]-a[2])*dz)/(length*length)
            v = max(0.0,min(1.0,(u-along)/(1-blend)))
            return tuple(inset_a[i]+v*(inset_b[i]-inset_a[i]) for i in range(3))
        # Split T-junctions and steps so a partly shared edge stays traversable.
        n = math.ceil(length/24)
        start = None
        for j in range(n+1):
            exposed = False
            if j<n:
                x,y,z = point((j+0.5)/n)
                exposed = not any(floor.has_floor(x-d*nx,y,z-d*nz) for d in PROBE_DISTANCES)
                if exposed and not widened:
                    exposed = (not ramp_exit and
                               not any(ceiling.has_floor(x+d*nx,y,z+d*nz,overhead=True)
                                       for d in (0,60,130)) and
                               not wall_behind(native_walls,x,y,z,nx,nz))
            if exposed and start is None:
                start = j
            if not exposed and start is not None:
                p,q = wall_point(start/n),wall_point(j/n)
                if math.hypot(q[0]-p[0],q[2]-p[2]) >= 1:
                    walls.add_wall(p,q)
                    count += 1
                start = None
    if not count:
        return data,0
    result = bytearray(data[:wall_pos])
    if pipe_room or walkway_room:
        new_floor = floor.pack()
        delta = len(new_floor)-(ceiling_pos-floor_pos)
        result[floor_pos:ceiling_pos] = new_floor
        struct.pack_into("<Q",result,24,struct.unpack_from("<I",new_floor,4)[0])
        struct.pack_into("<Q",result,32,ceiling_pos+delta)
        struct.pack_into("<Q",result,48,wall_pos+delta)
    wall_blob = walls.pack()
    struct.pack_into("<Q",result,56,struct.unpack_from("<I",wall_blob,4)[0])
    result.extend(wall_blob)
    # Read the rebuilt wall index using the same on-disk invariants as original
    # rooms. Floor and ceiling bytes were copied verbatim.
    checked = Grid(wall_blob)
    assert len(checked.triangles)==len(walls.triangles)
    return result,count


def main(source, output):
    rooms = spans = 0
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(output,"x") as dst:
        dst.comment = src.comment
        for info in src.infolist():
            if info.filename.endswith(".hdt"):
                data,n = build_room(src.read(info),info.filename)
                dst.writestr(info,data)
                rooms += bool(n)
                spans += n
            else:
                with src.open(info) as inp, dst.open(info,"w") as out:
                    shutil.copyfileobj(inp,out,1024*1024)
    with zipfile.ZipFile(output) as dst:
        assert dst.testzip() is None
    print(f"{rooms} rooms, {spans} wall segments")


if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
