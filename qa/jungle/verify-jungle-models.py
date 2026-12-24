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
    "v": 946,
    "tri": 1816,
    "bones": 5,
    "frames": 19,
    "bounds": [
      [
        -1.791,
        -1.47,
        0.045
      ],
      [
        1.791,
        1.576,
        1.868
      ]
    ],
    "sha256": "af8b368676003d2901be7a8f9488cd122d577d8ce7a814a687c42bcb292bf136",
    "texture_sha256": "fce310040da4fe4132c89566598d3779d12f86c0591359ac0a175355d783b517"
  },
  {
    "model": "JGCENTI.DDD",
    "texture": "JGCENTT.JPG",
    "v": 2202,
    "tri": 3924,
    "bones": 25,
    "frames": 19,
    "bounds": [
      [
        -2.1,
        -3.962,
        0.003
      ],
      [
        2.1,
        3.972,
        1.714
      ]
    ],
    "sha256": "c452d23781f611df3c7d8cf474d83fad95048afbc0325592701029803ea60e41",
    "texture_sha256": "a5f0c38392ada898bfe8911292c1aa48149406f4f4743357bc696846fcea3abf"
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
