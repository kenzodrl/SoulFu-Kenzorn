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
    "v": 1188,
    "tri": 2160,
    "bones": 5,
    "frames": 19,
    "bounds": [
      [
        -1.808,
        -1.712,
        -0.01
      ],
      [
        1.808,
        1.64,
        2.27
      ]
    ],
    "sha256": "54863bf45b1e373f627aace66a14076f8831fa32199ea6e6e86fccd7bce99a36",
    "texture_sha256": "655dfc4d39234c6cf742a2c4290ad75db1be3bddf2c7d6b699e6589c1b5cc806"
  },
  {
    "model": "JGCENTI.DDD",
    "texture": "JGCENTT.JPG",
    "v": 2232,
    "tri": 3984,
    "bones": 25,
    "frames": 19,
    "bounds": [
      [
        -2.1,
        -3.972,
        0.003
      ],
      [
        2.1,
        3.962,
        1.714
      ]
    ],
    "sha256": "39853a1e901fb785f52500d16d6852aa5e58dbf1a667a0af722f413a06754bea",
    "texture_sha256": "9aa76ad9f2ba2236de6d4c698460aaf8b50f6d005761f0ee8a797c7330f26a0e"
  },
  {
    "model": "JGJAGUAR.DDD",
    "texture": "JGJAGUT.JPG",
    "v": 1556,
    "tri": 2652,
    "bones": 7,
    "frames": 19,
    "bounds": [
      [
        -0.952,
        -2.417,
        -0.02
      ],
      [
        0.952,
        3.428,
        2.53
      ]
    ],
    "sha256": "5ebb64d5b89574bbb661543e4755df6dc478a15cf2a72bb55b4744e1cb475d2f",
    "texture_sha256": "1a8a63ffd8eba4154d804fcaefec993aa9bf351dc69be8c3d5e519802e3bc5cd"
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
        -1.882,
        -1.637,
        -0.05
      ],
      [
        1.65,
        1.636,
        3.918
      ]
    ],
    "sha256": "39f4363ad0a09995b6a602706657476bf685b3095efbfef509a259fd280a7838",
    "texture_sha256": "586009be56d32e8f214e76523d3b0212eeeff9cdeb5664dcc24fff606edefb8c"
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
        -0.88,
        0.01
      ],
      [
        2.08,
        0.68,
        5.14
      ]
    ],
    "sha256": "81b4377df10b587a6649fb5267c2b5ec46b70ffc6fc9df15f8314f4afd1d3af4",
    "texture_sha256": "ed4e73ea9f1f94015530ffaf64577abc2d914408c9e634dc66da49132e5ece20"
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
