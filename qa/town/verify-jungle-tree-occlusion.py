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
    "room_sha256": "f021d4ea8339bc99e31e11bd0b5180f4143215bb6ff472e8abe9701fcfe430fd",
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
    "room_sha256": "58326f328d8060e4a0dd8fe206e2820c312630fc75b3d32131ab50ce9ec8e5a3",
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
    "room_sha256": "acb2e76aabcd0191e7c80bca009565ee951a5131ccd5d85df595bbd00953eabf",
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
    "room_sha256": "952c9b270869922883ac30344ed50d5657d9e3feae8ec26f3d5dba8f6cb5bbda",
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
    "room_sha256": "cee5b09a63c6ea7220a66dc19a8430fd2c0837ddbdc8f431fb78be0d10686ecb",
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
    "room_sha256": "465cb9ee3910a902222cd9c39244671f64854406f291ee6851b5a1b8d6eb126c",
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
    "room_sha256": "3f7c292b492bb88b7b48dae173672c30734cf7b4ac1c5f31b3d2cf77a802ae29",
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
    "room_sha256": "9d93c1162ec3df7fad8dff3f10de91334a00cfacd33559c66c9e6cce87c38dd1",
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
    "room_sha256": "e07f7ed5d93225585dc667c05f79fae34af5958349ffe6051e94912726444468",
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
    "room_sha256": "418f6a81d66338ab634d77efe2fd90c65129fa5cfe2b8a0f2149f465503af3b6",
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
    "room_sha256": "d94f56dd5a81a09ba8b13536ad5dedfc9e247c77664adc96dcbe5a72901037cf",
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
    "room_sha256": "7c8191ff43ecee9cba27741badb16ab29aaa667421c98d36a5c5606b8bc6316f",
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
    "room_sha256": "74915afd1bb422454a345f78d2ccbaed1b79fea773443fa9d6c8f1892d6edff6",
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
    "room_sha256": "f192f74dea0e410366215d4895bf2eb2205d9c1f058220dff70ab82c24d347be",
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
    "room_sha256": "f8457e67b2fcecf9c1efe09d18e284016e7890414f197e4b94b0f735a1bfc83d",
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
    "room_sha256": "137be9b60d6df5e88fd6d6fe2d08a33b602a2ed77a0b0a079e76868f324b6ecc",
    "metadata_sha256": "175798ee0d01e095350b94edb6c7e4c7f59a1e9daaac1f34a581592ba4b356f9",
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
    "room_sha256": "e95e65d4565153f181ba371f119cf42e1826cca550059176842a0397039c0c08",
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
