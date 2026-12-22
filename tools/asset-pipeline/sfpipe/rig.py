"""Skeleton mathematics: the engine's own posing, and node transforms.

Space. The engine is Z up with +Y as the front of a model, and its axes are
mirrored against glTF. Swapping Y and Z gives glTF's Y up, +Z front, and turns
the mirror around, so every triangle also changes its winding.

Bones. A native bone is a segment between two joints plus a front direction.
Its length changes between frames, so one node per bone turns and moves
(`b03 saddle`) and a child without children stretches the skin (`b03.skin`).
"""
import numpy as np

from .errors import AssetError

FPS = 62.5                      # one native frame per 16 ms game tick
FRONT = 32767.0                 # length one of a front direction


def to_gltf(points):
    return np.asarray(points, float)[..., [0, 2, 1]]


to_native = to_gltf             # swapping twice is the identity


def normalise(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def bone_vectors(shape, frame):
    """Start points, bone vectors and front directions of one frame."""
    joints = frame.joints.astype(float)
    start = joints[shape.bone_joints[:, 0]]
    along = joints[shape.bone_joints[:, 1]] - start
    return start, along, frame.fronts / FRONT


def weights_of(shape):
    """The two weights of each vertex, as render.c computes them."""
    first = ((shape.weights & 127).astype(int) << 1) / 255.0
    return np.stack([first, 1 - first], axis=1)


def bind_frames(model):
    """First frame that uses each shape; the engine binds the skin there."""
    out = [None] * len(model.shapes)
    for i, frame in enumerate(model.frames):
        if out[frame.base] is None:
            out[frame.base] = i
    return out


def pose(shape, bind, frame, body=None):
    """Posed vertices in native units: what the engine draws in a frame.

    With `body`, the frame belongs to that shape, whose bones carry this one.
    """
    if not len(shape.verts):
        return np.zeros((0, 3))
    points = shape.verts.astype(float)
    total = np.zeros_like(points)
    s0, l0, f0 = bone_vectors(shape, bind)
    s1, l1, f1 = bone_vectors(body or shape, frame)
    side0, side1 = normalise(np.cross(f0, l0)), normalise(np.cross(f1, l1))
    square = np.maximum((l0 * l0).sum(axis=1), 1e-12)
    weight = weights_of(shape)
    for k in (0, 1):
        b = shape.binds[:, k]
        away = points - s0[b]
        h = (away * l0[b]).sum(axis=1) / square[b]
        rest = away - h[:, None] * l0[b]
        f = (rest * f0[b]).sum(axis=1)
        s = (rest * side0[b]).sum(axis=1)
        placed = s1[b] + h[:, None] * l1[b] + f[:, None] * f1[b] \
            + s[:, None] * side1[b]
        total += weight[:, k:k + 1] * placed
    return total


def parents(shape):
    """Parent bone of each bone: the one that ends where this one starts."""
    ends = {}
    for b, (_, end) in enumerate(shape.bone_joints.tolist()):
        ends.setdefault(end, b)
    out = []
    for b, (start, _) in enumerate(shape.bone_joints.tolist()):
        p = ends.get(start)
        # Walk up to refuse a loop of bones.
        walk, seen = p, {b}
        while walk is not None and walk not in seen:
            seen.add(walk)
            walk = out[walk] if walk < len(out) else None
        out.append(None if walk is not None and walk in seen else p)
    return out


def bone_matrices(shape, frame, unit):
    """World matrix of each bone in glTF space, without the stretch.

    X is the front direction made square to the bone, Y goes along the bone.
    Returns the matrices and the bone lengths.
    """
    start, along, front = bone_vectors(shape, frame)
    start, along, front = to_gltf(start), to_gltf(along), to_gltf(front)
    length = np.linalg.norm(along, axis=1)
    y = normalise(along)
    x = front - (front * y).sum(axis=1)[:, None] * y
    weak = np.linalg.norm(x, axis=1) < 1e-6
    if weak.any():
        # Front along the bone: any square direction, the native copy has it.
        spare = np.where(np.abs(y[:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])
        x[weak] = (spare - (spare * y).sum(axis=1)[:, None] * y)[weak]
    x = normalise(x)
    out = np.tile(np.eye(4), (len(y), 1, 1))
    out[:, :3, 0], out[:, :3, 1], out[:, :3, 2] = x, y, np.cross(x, y)
    out[:, :3, 3] = start * unit
    return out, length * unit


def quaternion(m):
    """Unit quaternions x y z w of rotation matrices (n, 3, 3)."""
    m = np.asarray(m, float)
    t = np.stack([m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2],
                  m[:, 1, 1] - m[:, 0, 0] - m[:, 2, 2],
                  m[:, 2, 2] - m[:, 0, 0] - m[:, 1, 1],
                  m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]], axis=1)
    best = t.argmax(axis=1)
    q = np.zeros((len(m), 4))
    a, b, c, d = m[:, 2, 1], m[:, 0, 2], m[:, 1, 0], np.sqrt(
        np.maximum(t.max(axis=1) + 1, 0))
    e, f, g = m[:, 1, 2], m[:, 2, 0], m[:, 0, 1]
    half = 0.5 / d
    cases = [np.stack([d / 2, (c + g) * half, (b + f) * half,
                       (a - e) * half], 1),
             np.stack([(c + g) * half, d / 2, (a + e) * half,
                       (b - f) * half], 1),
             np.stack([(b + f) * half, (a + e) * half, d / 2,
                       (c - g) * half], 1),
             np.stack([(a - e) * half, (b - f) * half, (c - g) * half,
                       d / 2], 1)]
    for i, case in enumerate(cases):
        q[best == i] = case[best == i]
    return normalise(q)


def rotation(q):
    """Rotation matrices of quaternions x y z w, any leading shape."""
    x, y, z, w = np.moveaxis(normalise(np.asarray(q, float)), -1, 0)
    return np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w),
                  2 * (x * z + y * w)], -1),
        np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
                  2 * (y * z - x * w)], -1),
        np.stack([2 * (x * z - y * w), 2 * (y * z + x * w),
                  1 - 2 * (x * x + y * y)], -1)], -2)


def compose(t, q, s):
    """Matrices from translation, rotation and scale, any leading shape."""
    out = np.zeros(np.shape(t)[:-1] + (4, 4))
    out[..., :3, :3] = rotation(q) * np.asarray(s, float)[..., None, :]
    out[..., :3, 3] = t
    out[..., 3, 3] = 1
    return out


def rigid_inverse(m):
    out = np.zeros_like(m)
    turn = np.swapaxes(m[..., :3, :3], -1, -2)
    out[..., :3, :3] = turn
    out[..., :3, 3] = -(turn @ m[..., :3, 3:])[..., 0]
    out[..., 3, 3] = 1
    return out


def lean(shape, frame):
    """What bone_matrices drops of a front: (square part, part along bone)."""
    _, along, front = bone_vectors(shape, frame)
    y = normalise(along)
    c = (front * y).sum(axis=1)
    return np.linalg.norm(front - c[:, None] * y, axis=1), c


def loose_joints(shape):
    """Joints that no bone touches (collision points and the like)."""
    used = set(shape.bone_joints.reshape(-1).tolist())
    return [j for j in range(len(shape.joint_sizes)) if j not in used]


def smooth_normals(shape):
    """Normals of the bind pose, shared by all faces around a vertex."""
    out = np.zeros((len(shape.verts), 3))
    points = shape.verts.astype(float)
    for layer in shape.layers:
        if layer.mode and len(layer.tris):
            v = layer.tris[..., 0].astype(int)
            a, b, c = points[v[:, 0]], points[v[:, 1]], points[v[:, 2]]
            face = normalise(np.cross(c - a, b - a))
            for k in range(3):
                np.add.at(out, v[:, k], face)
    flat = np.linalg.norm(out, axis=1) < 1e-9
    out[flat] = [0, 0, 1]
    return normalise(out)


def check_rig(shape, name):
    if (np.diff(shape.bone_joints.astype(int), axis=1) == 0).any():
        raise AssetError('E_JOINT', f'{name}: a bone starts and ends in the '
                         'same joint')
