import hashlib,json,sys
from pathlib import Path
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
    "room_sha256": "ef0319be9c4ac49baf1df3bc8ba1a82eb09d2fbfae58b12e9f6797e9bc64ee9b",
    "metadata_sha256": "ccbe68f1d7aee3a7f6e0cf9ba73546cff99dde470158fe7a243ad71de7c8d4ec"
  },
  {
    "room": "JUNGLE00",
    "metadata": "JNGOCC01.DAT",
    "groups": 114,
    "owned_vertices": 17351,
    "full_tree_faces": 25852,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "e6e35cb05ae0b9aadd5b1092b8b654366338db3fdcfff1b13b8ac66ce1a1d88a",
    "metadata_sha256": "a8f90143e67ebd26abb97ca0c8b710389622bd87d9335416026f7a8b69e94d4f"
  },
  {
    "room": "JUNGLE01",
    "metadata": "JNGOCC02.DAT",
    "groups": 136,
    "owned_vertices": 20676,
    "full_tree_faces": 30838,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "46592811466208707efad996da626de27e4345479a9c1e26d6235e79a717b8bd",
    "metadata_sha256": "6353f1ea99e5029d0886b6cdfd9cbec0ac01a86382cc8226866260daf109b3bb"
  },
  {
    "room": "JUNGLE02",
    "metadata": "JNGOCC03.DAT",
    "groups": 133,
    "owned_vertices": 18454,
    "full_tree_faces": 27524,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "13d1c540ebad0cc9b0ce7c3983ed84b3ebf77f4d7ab161aee00cbf8514c9f140",
    "metadata_sha256": "13a1f15950dabd96463320384cce94effca524479fee3e31beb8fab09fa28636"
  },
  {
    "room": "JUNGLE03",
    "metadata": "JNGOCC04.DAT",
    "groups": 107,
    "owned_vertices": 14450,
    "full_tree_faces": 21674,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "ae55c4f1aec1e7cd033430636e649a25c9fab18daaf880e8857a2ed0ae9680fb",
    "metadata_sha256": "520d3569ff137ebbc99b5f3ea1748385dd75ecbafb68f841286810577dd51164"
  },
  {
    "room": "JUNGLE04",
    "metadata": "JNGOCC05.DAT",
    "groups": 156,
    "owned_vertices": 22899,
    "full_tree_faces": 34230,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "8c05e60aafbee1dd85b96fe5732cbfbb4137ee24d9397348916351e13e44242a",
    "metadata_sha256": "b82e0c7ae3bdb9812c6905c36a294e66f895559423db6f011159834372e27f05"
  },
  {
    "room": "JUNGLE05",
    "metadata": "JNGOCC06.DAT",
    "groups": 125,
    "owned_vertices": 18152,
    "full_tree_faces": 27070,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "938d10d4d12798dd130dd010f6214bbe1e87b67321aeaa24c5e446795b310cad",
    "metadata_sha256": "d002c420cbd241b20c7119cb701f042f04a7a326a69bb558acd597e8b92bcda1"
  },
  {
    "room": "JUNGLE06",
    "metadata": "JNGOCC07.DAT",
    "groups": 134,
    "owned_vertices": 18647,
    "full_tree_faces": 27870,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "7c26ac161a070f67847b91e4c9fe9ac7e33e7f905fa0b6e9f559d9574951e927",
    "metadata_sha256": "52e290fbeb03a178f248d413be2a5aa668889b7677bfbdb1483b8feb6c357d93"
  },
  {
    "room": "JUNGLE07",
    "metadata": "JNGOCC08.DAT",
    "groups": 148,
    "owned_vertices": 22482,
    "full_tree_faces": 33528,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "8316eb4194a2157c9c47bc373599d4103e0ea0dd09cb97248d4718ca5b5af75a",
    "metadata_sha256": "00f7352fe10fe1f91eeef78198bfb749de5c1433613137525d0b1c5bf1e05467"
  },
  {
    "room": "JUNGLE08",
    "metadata": "JNGOCC09.DAT",
    "groups": 152,
    "owned_vertices": 21309,
    "full_tree_faces": 31868,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "2b1b3936a34a1ae4e78cd36eee1e3f792c61fc32a912592db4c915af088a9eee",
    "metadata_sha256": "e53382a7b853a2d5201ed6456d180ca163834ef07aadf2d671b1c2edaec628aa"
  },
  {
    "room": "JUNGLE09",
    "metadata": "JNGOCC10.DAT",
    "groups": 200,
    "owned_vertices": 29665,
    "full_tree_faces": 44284,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "ab74cf7a8adaac2207ec80b839fce0bfd2a817c6cf7537ac3afb882429aac96c",
    "metadata_sha256": "07b704503ecf9ec82576e2b1af0db2f80ab8cd67c0cada830ba6860274fe1926"
  },
  {
    "room": "JUNGLE10",
    "metadata": "JNGOCC11.DAT",
    "groups": 99,
    "owned_vertices": 14829,
    "full_tree_faces": 22070,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "1805d5ed846e5d9a17bea963b6f9952e44eec16565d8fef170922378eaa6e4ab",
    "metadata_sha256": "93568084b65ebf7e71423dc8cb80fd02b891801063ea15caca3ab11744b9b2c4"
  },
  {
    "room": "JUNGLE11",
    "metadata": "JNGOCC12.DAT",
    "groups": 148,
    "owned_vertices": 20124,
    "full_tree_faces": 30134,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "1261c025e70688933f40d76db2a7d590d10d226ca410955b44266b601aac3a38",
    "metadata_sha256": "dd42b9214f24c67a780c96d2bdb771e9e8b82761c8a9ec826bb0d5f5bee39f67"
  },
  {
    "room": "JUNGLE12",
    "metadata": "JNGOCC13.DAT",
    "groups": 122,
    "owned_vertices": 16562,
    "full_tree_faces": 24814,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "ad6d2cfdcfa32726fbb25fd07997a83f8e0fd934c5222669bc9fe93324e997ba",
    "metadata_sha256": "b1f65a3a1d44c2521ff96d406b0fe522847ec6d77ca2fc45774f5a01e0dd588c"
  },
  {
    "room": "JUNGBOS0",
    "metadata": "JNGOCC14.DAT",
    "groups": 123,
    "owned_vertices": 20638,
    "full_tree_faces": 30742,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "337abbd5f5dc2d70904450310366927f93fc594f96b4fd50cee1dc0942271376",
    "metadata_sha256": "e277c9ba9789314629198fe48bc4672ada99360cb5b61ce31ec2023c48ddb52c"
  },
  {
    "room": "JUNGBOS1",
    "metadata": "JNGOCC15.DAT",
    "groups": 115,
    "owned_vertices": 17351,
    "full_tree_faces": 25918,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "003e28a603e93cfc71b8ec2b2b2ba4473f8f3e507db8df209dc2d1dd8b4c08de",
    "metadata_sha256": "1528a674aa65d1ab34ab54ed740b92f2eead51fdc98ce04b3107b341ec5c32f5"
  },
  {
    "room": "JUNGSHRN",
    "metadata": "JNGOCC16.DAT",
    "groups": 120,
    "owned_vertices": 19430,
    "full_tree_faces": 28794,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "cff285288f904bce63dcae8aa26a89d2716fcbae467ae8395d65627dad49a890",
    "metadata_sha256": "5df7ee688ebad7dedd3302bb96be8cba257b965f43ed1c5fef7c2018e2ca233b"
  },
  {
    "room": "JUNGCAV0",
    "metadata": "JNGOCC17.DAT",
    "groups": 76,
    "owned_vertices": 13512,
    "full_tree_faces": 20094,
    "partial_faces": 0,
    "mean_match": 1,
    "room_sha256": "ad81897f688dd575cf4329f65321e220dc38d85dee96b5db4bcb60ebc2652742",
    "metadata_sha256": "881a30a9dbf6c9705b0948d8fbb14222358348f12c459ef8122c786b371e2f7e"
  }
]
for x in expected:
    room=source.read(x["room"]+".SRF");meta=source.read(x["metadata"])
    assert hashlib.sha256(room).hexdigest()==x["room_sha256"],x["room"]
    assert hashlib.sha256(meta).hexdigest()==x["metadata_sha256"],x["metadata"]
    assert meta[:4]==b"JTO1" and meta[6]==x["groups"]
    assert int.from_bytes(meta[4:6],"big")==len(srf.decode(room,x["room"]).verts)
print(json.dumps({"rooms":len(expected),"groups":sum(x["groups"]for x in expected),"native_room_geometry_unchanged":True},indent=2))
