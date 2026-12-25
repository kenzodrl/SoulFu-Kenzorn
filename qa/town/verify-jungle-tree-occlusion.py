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
    "room_sha256": "92dba1a82171c7e0c13185145868168c4d3234e6a3214e9f5a7a42bdce21e4cf",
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
    "room_sha256": "0c8e4a9ce2a8dca4a9afb637b24c4f7279e1d0e6cf3e6e4de9ed8629f561a2aa",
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
    "room_sha256": "beb6b1f27dfdd03d5bbc1686309d52d7f0899d145fe8a94630d0170e0b105a77",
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
    "room_sha256": "a2d90e17ed212bdd5256c6ff2f3b20bbe474af80ec1cc5227118fe26a456e277",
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
    "room_sha256": "c2af67b068fa3e0f7e01ca76e6c019c569aa08ce9ae6e082b0db8699d1f809b2",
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
    "room_sha256": "6380c0eee222ec7e82d5793a2d2e1bc9ed1a6d627887f3f8dadb0e3191476162",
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
    "room_sha256": "88dc388a4fc591babe5c8ccc4ab17bd307b22356cf1fd198f0be6b7f80b47b69",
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
    "room_sha256": "3d9f5cddf3a8f9e9e23506a17cad2ec68645f240dd16d04f690a36fd308b950e",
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
    "room_sha256": "19cb7317158b2659aa3b181ae980d1beb792e1bbe1ed712c6e8f870fc15775da",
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
    "room_sha256": "fb52d844d0f5b43d248d329c33b454759ccc365f9bafe73794e651b46f5d485c",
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
    "room_sha256": "35e0b4175b0af3b2bd5a81e2e0a10ca85272831897003d198c9fd60f0adafe2f",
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
    "room_sha256": "4ae63a2d8aad8ad25520025edfe08c2d1045cfd81f4e9bc5db82cf9825ee2593",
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
    "room_sha256": "a81fb805433d387dab98cce962cc0f0e7a1503e195c5d456a8db187b6b7b8603",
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
    "room_sha256": "d0b608bf09d9a16b168eb22e4666c251ff8378e2aa8323a362c9f820b8fde946",
    "metadata_sha256": "04f206fe8db820deaed02b5abdce073d5d8bdf7550427d41c71d4bcc7ba4b9c0",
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
