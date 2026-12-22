#define DEVTOOL
static const int sdf_dev_size[16]={[14]=2048000};
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define TRUE 1
#define FALSE 0
#define DETAIL_LEVEL_MAX 16
#define SDF_FILE_IS_RDY 14
#define SDF_FILE_IS_DDD 13
#define SDF_FLAG_WAS_UPDATED 128
#define log_message(...) fprintf(stderr,__VA_ARGS__)
#define sdf_index_get_data(i) (input)
#define sdf_index_set_data(i,p) result=(p)
#define sdf_get_new_index() slot
#define sdf_find_filetype(x,y) NULL
#define sdf_extra_files 1
#define sdf_read_unsigned_short(p) (((p)[0]<<8)|(p)[1])
#define sdf_read_unsigned_int(p) 0
#define sdf_write_unsigned_int(p,val) size_decoded=(val)
unsigned char *input,*result,slot[16],*mainbuffer,*subbuffer,*thirdbuffer,*fourthbuffer;
size_t size_decoded;
#include "stock.c"
int main(int argc,char **argv){
  mainbuffer=malloc(4194304);
  subbuffer=malloc(4194304);
  thirdbuffer=malloc(4194304);
  fourthbuffer=malloc(4194304);
  for(int i=1;i<argc;i++){
    FILE *f=fopen(argv[i],"rb");
    if(!f || !strrchr(argv[i], '/'))return 2;
    fseek(f,0,SEEK_END);size_t size=ftell(f);rewind(f);
    input=malloc(size);
    if(fread(input,1,size,f)!=size)return 2;
    fclose(f);
    unsigned char name[9]={0};
    sscanf(strrchr(argv[i],'/')+1,"%8[^.]",name);
    fprintf(stderr,"%-9s",name);
    if(!decode_ddd(slot,name))return 3;
    ddd_generate_model_action_list(result);
    for(int j=0;j<16;j++)for(int k=0;k<result[3];k++)render_pregenerate_normals(result,k,j);
    render_crunch_rdy(result);
    fprintf(stderr,"%zu\n",size_decoded);
    if(size_decoded>3800000 || !size_decoded)return 4;
    free(input);free(result);
  }
  free(mainbuffer);free(subbuffer);free(thirdbuffer);free(fourthbuffer);
  return argc==19?0:5;
}
