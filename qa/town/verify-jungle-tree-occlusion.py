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
    "room_sha256": "031699266437ac26e7ffc4d89efbffa07c617fb7842be76e8281d2630f7687b5",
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
    "room_sha256": "8a0d86f7ba7a99b81eccccf7f917973a170451ed44ce2f7866ca737ed57257b1",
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
    "room_sha256": "0e8a1165039eeec8edb77ac1ade3c3374898c1d180f79be06eb326e8591c7c10",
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
    "room_sha256": "edea5a483b709c00e1b5447e2038ce511550a3d371105ca6486060ac4cf2bd59",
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
    "room_sha256": "13430ef21cdd9de5a7a08ff86fcc3f90a4337a484e825dba2d7ed4839a5cacc5",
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
    "room_sha256": "5b2ee86015cc23f4c0a94d9c6d670a2b3dfc6c469799e9f687f500f2068526c1",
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
    "room_sha256": "0881ad36071ac8dcd8640fdfc87f1c03037bfaa20ea17cb211e58fc4ddbba89d",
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
    "room_sha256": "0ad74345fc6142f31c090c95fb71ad1c88a84b87af0298fc8fdb10a300dc3a0c",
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
    "room_sha256": "aaccf9c99e79aef24dac1a8ff9928bd462dfc57ccb69d64ec73a9a65bc3c60bf",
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
    "room_sha256": "fc7063e09b39bd2691b388b5051b9ead41aa1102cf01e1e8a5f8bad3cc28e092",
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
    "room_sha256": "cc40b51dfc3af14793fc35f5100e0dae5f51c8e00e5c1cf97162b1a4c7d9b487",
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
    "room_sha256": "b0b54aaafc80bab515eb1892b552513d8269ce3784624601bcea28a57e90ca39",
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
    "room_sha256": "516dc8973fe7044d58dc9b8a5ce77aac90eefb3f9f95dc343ddeeae0f52d24fa",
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
    "room_sha256": "2cb56e8aca2312f9ff68fe777b91f4f753f28b9f174f6653e1da6905b303a883",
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
    "room_sha256": "3c6ba514b7a38a98d6a5229b026839e68b6e95fa85840d431606cae96bbc5df7",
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
    "room_sha256": "7554929fb284fe3f3665420ce4f1600c9b019aee858eabfd2dc805c03217ea09",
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
    "room_sha256": "606edf4efdae3d22bab129d66cb7100d1167eee5fed549e8798ebe67b25ac6a5",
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
