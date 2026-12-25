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
    "room_sha256": "b17f4e1a4d8d3b9ecb6ecf39bc5fe30523a0c37848c34b60f9dadd65d6114115",
    "metadata_sha256": "7730e1083ccc7a4a27f9f26055f2fe854590e9bd5ae86dca8ebcdf34f09c6537",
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
    "room_sha256": "13f1d0c2bd31ce608494949cb4d095058e77a197004f2674b0e2f57e67264cd9",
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
    "room_sha256": "d8e5c01f2e5a1881a8a87bc53ac8ee4822e0ecb81d6652fb618c438abed752b9",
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
    "room_sha256": "77384d368cbdf177b2ae9732f6efd63006bf72736c83345dcbc2cac053532739",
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
    "room_sha256": "7d969d967ef0c31642974da54c22c8fdc4b53ffce0ee2b0d64a2168d6dc2958a",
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
    "room_sha256": "e7bd778ae7c4f4ec5bf6e3862248fa517f432f566129c2b5d86266aef0507070",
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
    "room_sha256": "3b617e11347f2abf3f136b48c8fe94507e4cd6e87abe4b87cfe2891393f7f115",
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
    "room_sha256": "585c2d52d8c8238ac4263b06935e39bcf142bbe63d5f72b42d510b95f3241b1b",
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
    "room_sha256": "e08f8462bd555f68f2d1aa5a9c53e8b3e9d38cb9d07c21b9978280c4ea048bcf",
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
    "room_sha256": "186276b44e4ddbba186917284e362aba9613804da265f82a356a12d98200ec1c",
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
    "room_sha256": "2b336b42bd377d73965e14c344bd718617b15d02432c6d089facffb0eb283db9",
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
    "room_sha256": "da6d82775ec051cf219e0f02dedde6cfeaea0c3669636c754073f0806ad59328",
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
    "room_sha256": "6faa1c10f6cad3941cfd91183dfc90c40fb301740938977a6351906977e946d8",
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
    "room_sha256": "1654922b2bce86b52e134e4dc18a39fd2eb98e1a370c722241f5c0b455dd0407",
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
    "room_sha256": "d0e7611de1403302860d056f5d813aab636aba8af6e29debd77c91ab17d5f7a7",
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
print(json.dumps({"rooms":len(expected),"groups":sum(x["groups"]for x in expected),"protected_portal_faces":sum(x["protected_frame_faces"]for x in expected),"native_tree_ownership_preserved_and_sign_vertices_unowned":True},indent=2))
