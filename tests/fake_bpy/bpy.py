"""Минимальная подделка bpy для проверки логики worker.py без Blender."""
import numpy as np

class _App:
    version_string = "5.2.0 (fake)"
app = _App()

class _Ops:
    class wm:
        @staticmethod
        def open_mainfile(filepath, load_ui=False):
            data.loaded = filepath
ops = _Ops()

class _Item:
    def __init__(self, ident, name):
        self.item_type, self.in_out, self.identifier, self.name = "SOCKET", "INPUT", ident, name

class _Iface:
    items_tree = [_Item("Socket_4", "Обхват 1-ой окружности"), _Item("Socket_8", "Кол-во колец")]

class _Sock:
    def __init__(self, v): self.default_value = v

class _Node:
    def __init__(self, inputs): self.inputs = inputs

class _Group:
    interface = _Iface()
    nodes = {"Subdivision Surface": _Node({"Level": _Sock(3)})}
    def interface_update(self, ctx): pass

class _Val:
    def __init__(self, v): self.value = v

class _Inputs:
    pass

class _Props:
    def __init__(self):
        self.inputs = _Inputs()
        for k, v in dict(Socket_4=6.0, Socket_8=4, Socket_15=99.0, Socket_3=8.7, Socket_6=8.0, Socket_5=12.0,
                         Socket_14=8.9, Socket_11=0.7, Socket_12=0.9, Socket_13=0.97, Socket_7=0.78).items():
            setattr(self.inputs, k, _Val(v))

class _Mod:
    """Как в Blender 5.2: входы через properties.inputs, [] не поддерживается."""
    type = "NODES"
    def __init__(self, name, show=True):
        self.name, self.show_viewport, self.node_group = name, show, _Group()
        self.properties = _Props()
        self.solver = "EXACT"

    def __getitem__(self, key):
        raise TypeError("bpy_struct[key]: this type doesn't support IDProperties")

class _Coll:
    def __init__(self, arr, key): self.arr, self.key = arr, key
    def __len__(self): return len(self.arr)
    def foreach_get(self, attr, out): out[:] = np.asarray(self.arr, dtype=out.dtype).ravel()

class _Mesh:
    def __init__(self, scale):
        self.vertices = _Coll([[0, 0, 0], [scale, 0, 0], [0, scale, 0]], "co")
        self.loop_triangles = _Coll([[0, 1, 2]], "vertices")
    def calc_loop_triangles(self): pass

class _Mods(list):
    def get(self, k):
        return next((m for m in self if m.name == k), None)

    def __getitem__(self, k):
        if isinstance(k, str):
            return next(m for m in self if m.name == k)
        return list.__getitem__(self, k)

class _Obj:
    def __init__(self):
        self.modifiers = _Mods([_Mod("GeometryNodes"), _Mod("Фаска")])
        self.hide_viewport = False
        self.matrix_world = np.eye(4).tolist()
    def hide_set(self, v): pass
    def update_tag(self): pass
    def evaluated_get(self, dg): return self
    def to_mesh(self): return _Mesh(self.modifiers[0].properties.inputs.Socket_4.value)
    def to_mesh_clear(self): pass

class _Data:
    loaded = None
    objects = {"Cube": _Obj()}
data = _Data()

class _DG:
    def update(self): pass
class _Ctx:
    def evaluated_depsgraph_get(self): return _DG()
context = _Ctx()
