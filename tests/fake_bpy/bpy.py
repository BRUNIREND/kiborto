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
    items_tree = [_Item("Socket_2", "Высота"), _Item("Socket_3", "Обхват на уровне 0"),
                  _Item("Socket_4", "Обхват 45%"), _Item("Socket_23", "Длина штанги, мм")]

class _Sock:
    def __init__(self, v): self.default_value = v

class _Socks(list):
    """node.inputs: по номеру и по имени, как в Blender."""
    def __init__(self, named):
        super().__init__(named.values())
        self._named = named
    def get(self, k): return self._named.get(k)

class _Node:
    bl_idname = "ShaderNodeMath"
    def __init__(self, inputs): self.inputs = _Socks(inputs)

class _Nodes(dict):
    def __iter__(self): return iter(list(self.values()))

class _Group:
    interface = _Iface()
    def __init__(self):
        self.name = "Голень • 4 сечения • обрезка и задний вырез"
        self.nodes = _Nodes({"Subdivision Surface": _Node({"Level": _Sock(3)}),
                      "Математика.118": _Node({"Value": _Sock(0.5), "Value_001": _Sock(75.0)}),
                      "Математика.119": _Node({"Value": _Sock(0.5), "Value_001": _Sock(107.0)})})
    def interface_update(self, ctx): pass

class _Val:
    def __init__(self, v): self.value = v

class _Inputs:
    pass

class _Props:
    def __init__(self):
        self.inputs = _Inputs()
        vals = dict(Socket_2=0.45, Socket_3=0.2432, Socket_4=0.337, Socket_5=0.464, Socket_6=0.4206,
                    Socket_9=0.84, Socket_10=0.88, Socket_11=0.93, Socket_12=0.94, Socket_13=0.0,
                    Socket_14=-0.0005, Socket_15=0.005, Socket_16=0.004, Socket_17=0.0101, Socket_18=0.0,
                    Socket_19=100.0, Socket_20=0.08, Socket_21=148.87, Socket_23=0.48,
                    Socket_1=36.8, Socket_31=75.0, Socket_32=107.0)
        for k, v in vals.items():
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
    def __init__(self, name="Голень • новая • 4 сечения", mods=("Форма • 4 сечения", "Стенка • 2 мм • равномерная")):
        self.name, self.parent = name, None
        self.modifiers = _Mods([_Mod(m) for m in mods])
        for m in self.modifiers:
            m.id_data = self
        self.hide_viewport = False
        self.matrix_world = np.eye(4).tolist()
    def hide_set(self, v): pass
    def update_tag(self): pass
    def evaluated_get(self, dg): return self
    def to_mesh(self):
        return _Mesh(self.modifiers[0].properties.inputs.Socket_4.value if self.modifiers else 0.01)
    def to_mesh_clear(self): pass

class _Objs(dict):
    """Как bpy.data.objects: по имени — объект, перебор — тоже объекты."""
    def __iter__(self):
        return iter(list(self.values()))

class _Data:
    loaded = None
    objects = _Objs({"Голень • новая • 4 сечения": _Obj(),
                     "Магниты • 9 пар • шаг 50 мм": _Obj("Магниты • 9 пар • шаг 50 мм"),
                     "GN • Основание": _Obj("GN • Основание", ("Полукольца • мм",)),
                     "Кулачок • рычаг": _Obj("Кулачок • рычаг", ())})
data = _Data()

class _DG:
    def update(self): pass
class _Ctx:
    def evaluated_depsgraph_get(self): return _DG()
context = _Ctx()
