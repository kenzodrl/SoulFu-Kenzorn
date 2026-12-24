"""Exact native model/texture validation for the five isolated concepts."""
import hashlib,json,sys
from sfpipe import ddd,sdf
from PIL import Image
import io
source=sdf.open_source(sys.argv[1])
expected=[
  {
    "model": "JGFROG.DDD",
    "texture": "JGFROGT.JPG",
    "v": 1108,
    "tri": 2000,
    "bones": 5,
    "frames": 19,
    "bounds": [
      [
        -1.808,
        -1.64,
        -0.01
      ],
      [
        1.808,
        1.712,
        2.27
      ]
    ],
    "sha256": "19edddb9518729fac29d54d6e86a107aec2265e2beae3c564cf3c8ccac9a821a",
    "texture_sha256": "b695099247c8251b0a0ad23b88ff816a655aa8461cdb6ebcbdfe375e1e555d0d"
  },
  {
    "model": "JGCENTI.DDD",
    "texture": "JGCENTT.JPG",
    "v": 1330,
    "tri": 2448,
    "bones": 25,
    "frames": 19,
    "bounds": [
      [
        -2.05,
        -3.714,
        0.016
      ],
      [
        1.95,
        3.851,
        1.376
      ]
    ],
    "sha256": "bd3697a2d39e30bc4b67fb6138b5c8a9cddacd681c716a96d77ca98da8df8160",
    "texture_sha256": "de5ab34fcf13fca672aa63c597f6ea120c65793a5f521571d3dc49736d6566d8"
  },
  {
    "model": "JGJAGUAR.DDD",
    "texture": "JGJAGUT.JPG",
    "v": 1431,
    "tri": 2402,
    "bones": 7,
    "frames": 19,
    "bounds": [
      [
        -0.952,
        -3.428,
        -0.02
      ],
      [
        0.952,
        2.415,
        2.53
      ]
    ],
    "sha256": "24e3a7ea6eda5e9a51cd936054e5914e37e63535bdc3648a23559a98c047263e",
    "texture_sha256": "d0f0d2435ce838e25284af2015a3d82b6838eba3b6072c087f8fbde54404b283"
  },
  {
    "model": "JGPLANT.DDD",
    "texture": "JGPLANTT.JPG",
    "v": 746,
    "tri": 1292,
    "bones": 4,
    "frames": 7,
    "bounds": [
      [
        -1.65,
        -1.636,
        -0.05
      ],
      [
        1.882,
        1.637,
        3.918
      ]
    ],
    "sha256": "7a42ff2b83c3a1c3f61689bcba321321d4fe6ea876346c9d6dde9edcd9fe42cd",
    "texture_sha256": "e9d31c5d334c9fd6e1ae53ebd0ac265e125489dec551b104d4d9e2f53c4a75d8"
  },
  {
    "model": "JGGOLEM.DDD",
    "texture": "JGGOLEMT.JPG",
    "v": 1644,
    "tri": 3066,
    "bones": 6,
    "frames": 19,
    "bounds": [
      [
        -2.08,
        -0.68,
        0.01
      ],
      [
        2.08,
        0.88,
        5.14
      ]
    ],
    "sha256": "9fe8d979520a0b3ef862a4ad01f0ab7289dd36236a96867f3984f00c5d296f73",
    "texture_sha256": "3a03b7a5ae1f53379a780b98f228806f6d18fe75da60663490ccf4fb04feca70"
  }
]
for x in expected:
    raw=source.read(x["model"]);tex=source.read(x["texture"])
    assert hashlib.sha256(raw).hexdigest()==x["sha256"],x["model"]
    assert hashlib.sha256(tex).hexdigest()==x["texture_sha256"],x["texture"]
    m=ddd.decode(raw,x["model"]);ddd.check(m,x["model"])
    sh=m.shapes[0]
    assert len(sh.verts)==x["v"] and sh.triangles==x["tri"]
    assert len(sh.bone_ids)==x["bones"] and len(m.frames)==x["frames"]
    assert m.frames[0].action==0 and m.frames[1].action==1
    assert Image.open(io.BytesIO(tex)).size==(256,256)
    assert ddd.encode(m)==raw
print(json.dumps(expected,indent=2))
