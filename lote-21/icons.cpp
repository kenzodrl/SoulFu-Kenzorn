// Sprite compiler for the game's indexed PCX format. No external art inputs.
// A shared palette keeps the 64px inventory tiles, thought bubbles and
// projectiles readable against both the town and the darker dungeon floors.
#include <array>
#include <cmath>
#include <fstream>
#include <string>
#include <algorithm>
#include <stdexcept>

using Byte=unsigned char;
constexpr int key=0,ink=1,steel=2,iron=3,silver=4,brown=5,wood=6,leather=7,
    brass=8,gold=9,shine=10,glass=11,jade=12,glow=13,white=14,red=15,ember=16,cream=17;
constexpr int palette[256]={
    0xff00ff,0x0d0b16,0x252434,0x53495c,0x9c9baa,0x55231e,0x994526,0xc76830,
    0xb35e21,0xf4ad3f,0xffef98,0x075264,0x14b7ad,0x74fff0,0xfff9dd,0xbd281a,0xff6813,0xeac990};
constexpr double tau=6.283185307179586;
struct Canvas {
    Byte pix[64][64]={};
    void stroke(double x,double y,double ex,double ey,double r,int c){
        double dx=ex-x,dy=ey-y;
        for(int v=0;v<64;v++) for(int u=0;u<64;u++){
            double t=std::clamp(((u-x)*dx+(v-y)*dy)/std::max(0.01,dx*dx+dy*dy),0.,1.);
            if(std::hypot(u-x-t*dx,v-y-t*dy)<=r) pix[v][u]=c;
        }
    }
    void disc(double x,double y,double r,int c){stroke(x,y,x,y,r,c);}
    void pipe(int a,int b,int c,int d,int r,int body,int rim){
        stroke(a,b,c,d,r+2,ink);stroke(a,b,c,d,r,body);
        stroke(a-1,b-r*.48,c-1,d-r*.48,std::max(1.,r*.26),rim);
    }
    void lens(int x,int y,int r,int color=jade){
        disc(x,y,r+2,ink);disc(x,y,r,gold);disc(x,y,r-2,steel);
        disc(x,y,r*.60,color);disc(x-1,y-1,r*.41,color==jade?glow:shine);
        disc(x-r*.24,y-r*.29,std::max(1.,r*.15),white);
    }
    void wheel(int x,int y,int r){
        for(int i=0;i<8;i++){
            double a=i*tau/8;
            pipe(x,y,int(x+cos(a)*r),int(y+sin(a)*r),r/4,brass,gold);
        }
        lens(x,y,r);
    }
    void panel(bool skill){
        for(int y=2;y<62;y++) for(int x=2;x<62;x++){
            int d=std::min({x,y,63-x,63-y});
            if((x<5||x>58)&&(y<5||y>58)) continue;
            pix[y][x]=d<=3?ink:d==4?shine:d==5?gold:d==6?brass:d<9?ink:
                skill?(y<39?glass:steel):(y<35?wood:brown);
        }
        for(int x:{6,57}) for(int y:{6,57}){
            disc(x,y,4,ink);disc(x,y,2,gold);disc(x-1,y-1,1,shine);
        }
    }
    void bubble(){
        disc(11,55,6,ink);disc(11,55,3,cream);disc(31,30,30,ink);disc(31,30,27,cream);
        disc(31,29,25,white);
    }
    void draw(int p){
        switch(p){
        case 0:
            pipe(14,49,42,17,5,brown,leather);pipe(16,49,22,43,6,brass,gold);
            wheel(37,25,15);break;
        case 1:
            for(int x:{16,30,44}){
                pipe(x,44,x+4,23,5,brass,gold);pipe(x+4,25,x+6,17,4,steel,silver);
                pipe(x-3,44,x+3,45,2,gold,shine);
            }break;
        case 2:
            pipe(16,49,23,34,5,wood,leather);pipe(20,39,47,15,6,iron,silver);
            pipe(38,15,49,26,4,brass,gold);wheel(25,35,7);break;
        case 3:
            pipe(28,21,39,11,3,brass,shine);disc(43,11,6,red);disc(42,10,4,ember);disc(41,9,2,shine);
            lens(31,36,17);pipe(17,30,44,42,2,brass,gold);disc(25,26,3,white);break;
        case 4:
            pipe(17,48,39,26,5,iron,silver);pipe(42,21,50,13,5,red,ember);
            pipe(36,18,45,27,4,brass,gold);lens(22,28,10,ember);break;
        case 5:case 7:
            for(int x:{16,25})pipe(x,32,x,15,3,iron,gold);
            pipe(17,41,43,41,9,steel,iron);pipe(25,32,33,32,10,wood,leather);
            if(p==5){pipe(30,27,51,19,5,brass,shine);pipe(46,13,51,24,3,iron,gold);}
            else {pipe(30,23,50,18,3,steel,gold);pipe(31,30,52,25,3,steel,gold);}
            lens(29,29,6);for(int x:{17,30,43})lens(x,43,5,brass);break;
        case 6:
            pipe(16,38,46,38,7,wood,brass);
            for(int x:{18,28,38})pipe(x,34,x-4,22,3,brass,shine);
            pipe(26,24,49,16,4,iron,gold);lens(17,44,8);lens(44,44,8);break;
        case 8:
            pipe(23,25,15,13,2,brass,gold);pipe(31,40,31,19,7,wood,leather);
            for(int x:{16,46})lens(x,29,10);
            pipe(22,49,40,49,2,brass,gold);lens(31,39,6);break;
        case 9:case 10:case 11:case 12:case 13:case 14:
            disc(31,35,18,ink);disc(31,35,16,p%2?wood:iron);
            pipe(14,44,48,44,4,brass,gold);
            if(p==9){
                pipe(19,29,31,39,7,brass,gold);pipe(31,39,44,29,7,brass,gold);
                for(int x:{19,44}){
                    pipe(x,29,x,15,7,brass,gold);pipe(x,18,x,12,7,jade,glow);
                }
                disc(32,23,7,ink);disc(32,23,5,gold);stroke(32,20,32,26,1,shine);
            }
            if(p==10){
                for(int x:{16,46}){pipe(x,15,31,38,2,brass,shine);lens(x,15,6);}
                lens(31,34,8);
            }
            if(p==11){pipe(22,21,40,21,7,steel,gold);pipe(31,35,50,25,5,brass,gold);lens(49,25,7);}
            if(p==12){pipe(22,22,22,13,4,iron,gold);pipe(40,22,40,10,4,iron,gold);wheel(31,32,10);}
            if(p==13){
                for(int y=11;y<=49;y++){
                    int w=y<16?5+(y-11)*3:y<29?20:49-y;
                    for(int dx=-w;dx<=w;dx++){
                        int rim=w-std::abs(dx);
                        pix[y][31+dx]=rim<2?ink:rim<6||y<17?gold:dx<0?glass:steel;
                    }
                }
                stroke(31,19,31,38,2,glow);stroke(22,26,40,26,2,glow);
            }
            if(p==14){for(int x:{16,31,46}){pipe(x,36,x,14+(x!=31)*7,4,brass,shine);lens(x,14+(x!=31)*7,5);}lens(31,35,7);}
            break;
        case 15:
            pipe(13,49,24,40,6,wood,leather);pipe(20,43,52,11,3,steel,silver);
            pipe(14,34,34,14,4,iron,gold);lens(35,14,5);lens(26,37,6);break;
        case 16:
            pipe(19,40,41,18,10,iron,silver);pipe(11,34,25,49,4,brass,gold);
            pipe(33,12,49,28,5,brass,shine);lens(31,29,7);break;
        case 17:
            pipe(13,51,32,32,4,ember,shine);pipe(26,38,44,20,9,steel,silver);
            pipe(33,16,47,30,3,brass,gold);pipe(43,17,53,8,5,red,ember);break;
        }
    }
    void save(const std::string &name,int n)const{
        std::ofstream file(name,std::ios::binary);
        std::array<Byte,128> h{};
        h[0]=10;h[1]=5;h[2]=1;h[3]=8;h[8]=h[10]=n-1;h[12]=h[14]=72;
        h[65]=1;h[66]=n;h[68]=1;
        file.write(reinterpret_cast<const char*>(h.data()),h.size());
        for(int y=0;y<n;y++) for(int x=0;x<n;x++)file.put(pix[y*(64/n)][x*(64/n)]);
        file.put(12);
        for(int c:palette)for(int shift:{16,8,0})file.put((c>>shift)&255);
        if(!file)throw std::runtime_error(name);
    }
};
int main(int argc,char**argv){
    if(argc!=2)return 1;
    std::string dir=std::string(argv[1])+"/=";
    for(int i=0;i<=16;i++){
        Canvas c;c.bubble();c.draw(i);c.save(dir+"KB"+std::to_string(i)+".PCX",32);
    }
    for(int i:{0,1,2,3,4,15,16}){
        Canvas c;c.panel(i==0);c.draw(i);c.save(dir+"KI"+std::to_string(i)+".PCX",64);
    }
    for(int i:{3,17}){
        Canvas c;c.draw(i);c.save(dir+"KP"+std::to_string(i)+".PCX",32);
    }
    return 0;
}
