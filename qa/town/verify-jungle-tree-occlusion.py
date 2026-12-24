import hashlib,json,sys,struct
import numpy as np
from sfpipe import sdf,srf
source=sdf.open_source(sys.argv[1])
expected=[
  {
    "room": "ELFTWN0",
    "metadata": "JNGOCC00.DAT",
    "groups": 126,
    "owned_vertices": 18377,
    "full_tree_faces": 27644,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "545f3215e8ec08fbe7748e5321b00554c59ce6050192f09937f12cc432422dc4",
    "metadata_sha256": "4cd82f1548c5183e814034f8350128ba15e75c1a4be555956b4fb2dd4c5e7203",
    "protected_vertices": 2256,
    "protected_frame_faces": 4224,
    "frame_vertex_floor": 40397,
    "frame_slot_triangle_base": {
      "13": 7078,
      "14": 0,
      "21": 0,
      "28": 14
    }
  },
  {
    "room": "JUNGLE00",
    "metadata": "JNGOCC01.DAT",
    "groups": 114,
    "owned_vertices": 17351,
    "full_tree_faces": 25852,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "f4c4b533468eccf7ffe4249c32afee83c9ae42500dc84b358ad0cde5fd7ee302",
    "metadata_sha256": "6107a6a860d89e864d7282e06edff405c8df808f97623d6695b91e7331cf7c31",
    "protected_vertices": 4584,
    "protected_frame_faces": 8712,
    "frame_vertex_floor": 21834,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE01",
    "metadata": "JNGOCC02.DAT",
    "groups": 136,
    "owned_vertices": 20676,
    "full_tree_faces": 30838,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "38474879fd7329e7ab90a1dca96de1d72005df26e97b375ed2e3350143da4110",
    "metadata_sha256": "430e6e98e92567903d5d994220e24b75d8d3f10ab1326a1003105f5fbe01f58a",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 23536,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE02",
    "metadata": "JNGOCC03.DAT",
    "groups": 133,
    "owned_vertices": 18454,
    "full_tree_faces": 27524,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "52d5c65d617fe87841f67dbcb460c634157fca1de5b5d3e8a214cb6f0e5bfe10",
    "metadata_sha256": "a0bcc9c05bc32b165565514c8b87c8804b7b9e0bed0ce8ff70606cca6e3aeae5",
    "protected_vertices": 2714,
    "protected_frame_faces": 5124,
    "frame_vertex_floor": 23228,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 14
    }
  },
  {
    "room": "JUNGLE03",
    "metadata": "JNGOCC04.DAT",
    "groups": 107,
    "owned_vertices": 14450,
    "full_tree_faces": 21674,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "1ba91d28a0ef5bf48507b9a0d5132bf8a7247dc78a426a8abf992b0cef448995",
    "metadata_sha256": "5a016e2188c4da55cacf6e41e290bc0c207833168df1544372b8cabae65aa7f1",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 16876,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE04",
    "metadata": "JNGOCC05.DAT",
    "groups": 156,
    "owned_vertices": 22899,
    "full_tree_faces": 34230,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "2bbb1f1c2f2c9a44f115c5b4cf299d3a54e59eb92cb11a27471f5fc70b7e226d",
    "metadata_sha256": "392b5a4b1663207356bc3ea6433f335c9a30679ea2900dfb3ca3808055645994",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 28075,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE05",
    "metadata": "JNGOCC06.DAT",
    "groups": 126,
    "owned_vertices": 18346,
    "full_tree_faces": 27402,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "17a927f6df32086e17ea1446cdb8514182dbf30016545d1cc88ba88136dc41ac",
    "metadata_sha256": "58c0935a192aff8d1ddfc09bd48b37ebbbb95c00b0cf2e45e46420cfe564d6d8",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 22460,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE06",
    "metadata": "JNGOCC07.DAT",
    "groups": 134,
    "owned_vertices": 18647,
    "full_tree_faces": 27870,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "2938e3eb655ec324d3c629c49ead92840406dcb6b716e3047e547f3686874d64",
    "metadata_sha256": "3f2fcacf8630a271c56b4cbbbb375f461effa9c486e65eb78e7e31064b917abc",
    "protected_vertices": 2714,
    "protected_frame_faces": 5124,
    "frame_vertex_floor": 22551,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 14
    }
  },
  {
    "room": "JUNGLE07",
    "metadata": "JNGOCC08.DAT",
    "groups": 148,
    "owned_vertices": 22482,
    "full_tree_faces": 33528,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "be1ddb04eab8df7f6a71a71ff372ec5935057357de2d4f0036a9709ee26fe225",
    "metadata_sha256": "81ed2d23db4244202b64b0d54a0e241865147660e7eb9341d608b9eab0778e81",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 25978,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE08",
    "metadata": "JNGOCC09.DAT",
    "groups": 152,
    "owned_vertices": 21309,
    "full_tree_faces": 31868,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "eb2411e491df3c8555ee294136e149fa186e136b517b696c598a08c58ffb3ed5",
    "metadata_sha256": "d9cfce58e388a8272fb528658cbd1c1450b39bb696783aeee9c0fee2d9408505",
    "protected_vertices": 5428,
    "protected_frame_faces": 10248,
    "frame_vertex_floor": 24930,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 28
    }
  },
  {
    "room": "JUNGLE09",
    "metadata": "JNGOCC10.DAT",
    "groups": 200,
    "owned_vertices": 29665,
    "full_tree_faces": 44284,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "c5bc61525b53d247046c83da811d46cec8251ca044dd15bf615f8d9dfbb48cf0",
    "metadata_sha256": "480d84a23a1554fce347117979edac15995f5f717d8aab9fd61a49f282d502f5",
    "protected_vertices": 4512,
    "protected_frame_faces": 8448,
    "frame_vertex_floor": 33724,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 28
    }
  },
  {
    "room": "JUNGLE10",
    "metadata": "JNGOCC11.DAT",
    "groups": 99,
    "owned_vertices": 14829,
    "full_tree_faces": 22070,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "3d7c525014b0be2b6e0b9a6bead14f0e3ced63af96aa0108085208f20b6249bc",
    "metadata_sha256": "165beee276d10fa72584a3b6eb40fcd975dc12d5f96783a3387042f94f73b7ba",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 18011,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE11",
    "metadata": "JNGOCC12.DAT",
    "groups": 148,
    "owned_vertices": 20124,
    "full_tree_faces": 30134,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "5b3f9fda81a40a4c8bd079bdf9e2451c01199e90aaf858b5bebb357bfdf87e80",
    "metadata_sha256": "766618ffcde46bc99f8b2cb03238d3c6cc919e1c19413c4bb059d79020f8503c",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 26210,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGLE12",
    "metadata": "JNGOCC13.DAT",
    "groups": 122,
    "owned_vertices": 16562,
    "full_tree_faces": 24814,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "6edf76eea6c4232946dc3737c2d13ddcbdeb69d229579609b2d2e9959d1ea523",
    "metadata_sha256": "c406f83f479850c23bfe0070bd8aec13f78f6f59da9f6f9437fec2d899a09d2c",
    "protected_vertices": 4071,
    "protected_frame_faces": 7686,
    "frame_vertex_floor": 20734,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 21
    }
  },
  {
    "room": "JUNGBOS0",
    "metadata": "JNGOCC14.DAT",
    "groups": 123,
    "owned_vertices": 20638,
    "full_tree_faces": 30742,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "459da0ebbbe9db41e7e8bdc4753cc0184db29975bab78fa7723d81e4ca706a7e",
    "metadata_sha256": "27776ba014f5ff28c03ad51aed6b0de0ad9d4d87e31d266d878ca3f28c9072c4",
    "protected_vertices": 2714,
    "protected_frame_faces": 5124,
    "frame_vertex_floor": 24253,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 14
    }
  },
  {
    "room": "JUNGBOS1",
    "metadata": "JNGOCC15.DAT",
    "groups": 115,
    "owned_vertices": 17351,
    "full_tree_faces": 25918,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "091ef76a54aa936cf43bdd540de20a9d25baf70cbc33e373b27e3eb918aa3573",
    "metadata_sha256": "40d7375b23a24ddf74515d21b4a0623b40cb80f158887bd6e0e666ba425b43b0",
    "protected_vertices": 2714,
    "protected_frame_faces": 5124,
    "frame_vertex_floor": 20624,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 14
    }
  },
  {
    "room": "JUNGSHRN",
    "metadata": "JNGOCC16.DAT",
    "groups": 120,
    "owned_vertices": 19430,
    "full_tree_faces": 28794,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "b7a02c4a237a698d5d6330716cae5a18f50fd0b9345c006741349d52456fb88f",
    "metadata_sha256": "90bbf8e8c38c14e3604bf44128c8fc0ce2d6fa22506d84157a8a9595d620ffb6",
    "protected_vertices": 2714,
    "protected_frame_faces": 5124,
    "frame_vertex_floor": 22367,
    "frame_slot_triangle_base": {
      "21": 0,
      "23": 0,
      "24": 0,
      "25": 14
    }
  },
  {
    "room": "JUNGCAV0",
    "metadata": "JNGOCC17.DAT",
    "groups": 76,
    "owned_vertices": 13512,
    "full_tree_faces": 20094,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "5e77123af1f23672948ad3ad6656ba5798941bb62b2f3e27414ac59afa2eafc9",
    "metadata_sha256": "50a51937cc8b6c019b35430994883325a33e5db5f29a57f04ca1483deef2575b",
    "protected_vertices": 1376,
    "protected_frame_faces": 2582,
    "frame_vertex_floor": 17286,
    "frame_slot_triangle_base": {
      "18": 0,
      "21": 0,
      "23": 0,
      "25": 14
    }
  }
]
for x in expected:
    raw=source.read(x["room"]+".SRF");meta=source.read(x["metadata"])
    assert hashlib.sha256(raw).hexdigest()==x["room_sha256"],x["room"]
    assert hashlib.sha256(meta).hexdigest()==x["metadata_sha256"],x["metadata"]
    actual=srf.decode(raw,x["room"])
    n,g,_=struct.unpack_from(">HBB",meta,4)
    assert meta[:4]==b"JTO1" and n==len(actual.verts) and g==x["groups"]
    owner=np.frombuffer(meta,dtype=np.uint8,offset=8+42*g)
    assert len(owner)==n and not np.any(owner[x["frame_vertex_floor"]:])
    for sl,base in x["frame_slot_triangle_base"].items():
        appended=actual.tris[int(sl)][base:]
        assert not np.any(owner[appended[:,:,0]]),(x["room"],sl,"portal frame ownership")
print(json.dumps({"rooms":len(expected),"groups":sum(x["groups"]for x in expected),"protected_portal_faces":sum(x["protected_frame_faces"]for x in expected),"native_room_geometry_unchanged":True},indent=2))
