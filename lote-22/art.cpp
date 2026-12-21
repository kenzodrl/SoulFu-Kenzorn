// Native 8-bit keyed PCX. The radial menu uses the silhouettes of the
// inventory art without its frames or thought bubbles.
#define main inventory_compiler_main
#include "../lote-21/icons.cpp"
#undef main
#include <cstdint>
#include <vector>
#include <cassert>

enum Metal { black=18, deep, blue, face, bevel, darkbrass, copper, sun, edge, aqua,
             turquoise, petrol, pale, rust, ruby, salmon, sea, shade, aged, amber,
             night, spark, bark, patina, oak0, oak1, oak2, oak3, oak4, oak5, copperBand, copperRim, greenBand, greenRim, blueBand, blueRim, count };
constexpr int colors[count-18]={
    0x0b0911,0x11131c,0x1d2131,0x29283a,0x44384a,0x6b3724,0xba652d,0xe8a54b,0xffdc83,0x75fff2,
    0x19b9b0,0x0f5761,0xfff5c9,0x692328,0xcc394a,0xff9e73,0x12414d,0x161421,0x835230,0xffbe60,
    0x121829,0xe5fff3,0x332335,0x437883,
    0x201215,0x321b19,0x42221c,0x542e20,0x663923,0x85492b,
    0xb65d25,0xffbc74,0x5c8138,0xb8db80,0x4b828f,0xa9dee5};

struct Plate {
    int w,h;
    std::vector<Byte> data;
    Plate(int w,int h):w(w),h(h),data(w*h){}
    template<class F> void paint(F f){
        for(int y=0;y<h;y++) for(int x=0;x<w;x++) data[w*y+x]=f(x+.5-w*.5,y+.5-h*.5);
    }
    void save(std::string path,bool wheel_face=false) const {
        assert(data[0]==key);
        std::ofstream s(path,std::ios::binary);
        std::array<Byte,128> a{};
        a[0]=10;a[1]=5;a[2]=1;a[3]=8;
        auto word=[&](int offset,int x){a[offset]=x&255;a[offset+1]=x>>8;};
        word(8,w-1);word(10,h-1);word(12,w);word(14,h);a[65]=1;word(66,w);a[68]=1;
        s.write((char*)a.data(),128);
        for(Byte p:data){assert(p<count);s.put(p);}
        s.put(12);
        for(int i=0;i<256;i++){
            int col=i<18?palette[i]:(i<(wheel_face?count:copperBand)?colors[i-18]:0);
            for(int shift:{16,8,0})s.put((col>>shift)&255);
        }
        if(!s)throw std::runtime_error(path);
    }
};
int stud(double x,double y,double size,int core){
    double d=std::hypot(x,y)/size;
    if(d>1)return key;
    if(d>.83)return black;
    if(d>.59)return y<0?edge:copper;
    if(d>.43)return black;
    if(d<.21)return pale;
    return core;
}
// Dark quarter-sawn oak, graded in the same steps as the classic sprites.
int oak(double x,double y,int tone){
    double grain=y+.036*x+2.0*sin(x*.04+y*.08)+.95*sin(x*.09-y*.17);
    double streak=sin(grain*.66)+.45*sin(grain*1.18)+.18*cos(x*.15+y*.09);
    return oak0+std::clamp(tone+(streak<-.55?-1:streak>.88?1:0),0,5);
}
int dial(double x,double y){
    double r=std::hypot(x,y),a=std::atan2(x,-y);
    double d=std::abs(std::remainder(a+tau/32,tau/16)), seams=r*std::sin(d);
    // Sixteen oak dividers, brass bezels, screw heads and a recessed hub.
    int metal=y+.35*x<0?sun:copper;
    if(r>253)return key;
    if(r>248)return black;
    if(r>245)return edge;
    if(r>240)return metal;
    if(r>237)return darkbrass;
    if(r>235)return black;
    for(double ring:{228.,139.}){
        int p=stud(seams,r-ring,ring==228?7:5.5,turquoise);
        if(p)return p;
    }
    if(r>223){
        if(std::abs(r-229)<1.6 && std::abs(std::remainder(a,tau/128))<.009)return sun;
        if(std::abs(std::remainder(a,tau/32))<.005)return aged;
        return oak(x,y,2);
    }
    if(r>221)return aged;
    if(r>144){
        if(seams<1.5)return sun;
        if(seams<3.4)return darkbrass;
        if(seams<6.2)return black;
        if(seams<8.4)return oak5;
        if(r<147)return black;
        double b=std::abs(std::remainder(a,tau/16));
        if(b<.055&&r>215+b*95)return copper;
        int slab=std::lround(a*16/tau);
        int slot=(slab+16)%16;
        // Match the existing clockwise plan order: weapons/ammo, hats, vehicles.
        int band=slot<6?copperBand:slot<12?greenBand:blueBand;
        if(r>204 && r<=213 && seams>8.4)
            return r>210?band+1:band;
        double grain=r*std::sin(a-tau*slab/16);
        return oak(r+72*slab,grain,(r<157||r>213)?1:(r<168||r>204)?2:3);
    }
    if(r>139)return black;
    if(r>136)return edge;
    if(r>132)return metal;
    if(r>128)return darkbrass;
    if(r>124)return black;
    if(r>121)return aged;
    if(r>116&&std::abs(std::remainder(a,tau/64))<.008)return bevel;
    return r>104?oak(x,y,1):night;
}
// A single upward-facing selection. The native quad command rotates it in
// increments of 22.5 degrees while every item illustration stays upright.
int sector(double x,double y,bool locked){
    y-=180;
    double r=std::hypot(x,y),a=std::abs(std::atan2(x,-y));
    double side=r*std::sin(tau/32-a);
    if(y>0||r>252||side<3.8)return key;
    if(r<143){
        if(r<114 || (143-r)+std::abs(x)*1.3>30)return key;
        if((143-r)+std::abs(x)*1.3>24)return black;
        return locked?salmon:aqua;
    }
    double edgeD=std::min({side-3.8,r-143.,252.-r});
    if(edgeD<2.6)return black;
    if(edgeD<5.7)return locked?salmon:aqua;
    if(edgeD<9.0)return locked?ruby:turquoise;
    if(r>=231)return locked?ruby:patina;
    if(r<=158)return locked?rust:sea;
    if(r>223&&std::abs(x)<14-std::abs(r-231)*1.6)return pale;
    return locked?(r>=186?rust:bark):(r>=186?petrol:sea);
}
int ribbon(double x,double y){
    x=std::abs(x);
    double d=std::min(30.-std::abs(y),246.-x-.83*std::abs(y));
    if(d<0)return key;
    if(d<4)return black;
    if(d<6)return y<0?edge:sun;
    if(d<10)return copper;
    if(d<13)return darkbrass;
    int p=stud(x-210,y,14,turquoise);
    if(p)return p;
    if(d<15)return black;
    if(x>193)return oak(x,y,3);
    return oak(x,y,y<-13?3:1);
}
void badge(Canvas& c,int kind){
    c.disc(32,32,30,ink);c.disc(32,32,27,kind==0?copper:turquoise);c.disc(32,32,23,deep);
    if(kind==0){
        c.disc(32,25,13,edge);c.disc(32,25,8,deep);
        for(int y=26;y<=46;y++)c.stroke(18,y,46,y,1,y<30?pale:sun);
        c.disc(32,35,4,brown);c.stroke(32,36,32,41,2,brown);
    }else if(kind==1){
        c.stroke(18,31,28,41,4,aqua);c.stroke(28,41,46,21,4,aqua);
    }else{
        for(int i=0;i<4;i++) {
            double a=i*tau/4;
            c.stroke(32+17*cos(a),32+17*sin(a),32,32,3,edge);
        }
        c.lens(32,32,11);
    }
}
// Exaggerate the distinguishing parts that would otherwise be lost at HUD size.
void recipe(Canvas& c,int n){
    if(n==8){ // rotor, twin gondolas and skids
        c.pipe(31,12,31,25,2,brass,gold);
        c.pipe(8,12,54,8,2,wood,leather);
        c.pipe(21,47,19,52,2,brass,gold);c.pipe(40,47,43,52,2,brass,gold);
        c.pipe(13,53,51,53,2,iron,silver);
        c.pipe(14,34,48,34,5,wood,leather);
        c.pipe(32,28,32,39,9,wood,leather);c.lens(32,32,8);
        c.lens(12,31,6);c.lens(51,31,6);
    }else if(n==15){ // long stock, scope and muzzle
        c.pipe(9,50,27,35,5,wood,leather);c.pipe(6,47,12,55,2,brass,gold);
        c.pipe(23,39,54,11,3,iron,silver);c.pipe(50,9,56,15,2,brass,shine);
        c.pipe(24,24,34,34,2,brass,gold);
        c.pipe(17,30,36,13,3,iron,silver);c.lens(37,12,5);
        c.lens(25,37,4,brass);
    }else if(n==16){ // shoulder grip, flared barrel and loaded red rocket
        c.pipe(28,38,30,49,4,wood,leather);
        c.pipe(20,41,43,18,10,iron,silver);
        c.pipe(11,34,26,49,4,brass,gold);
        c.pipe(42,19,53,8,5,red,ember);
        c.pipe(33,10,52,29,4,brass,shine);
        c.pipe(20,24,36,40,2,wood,leather);c.lens(29,30,6,ember);
    }else c.draw(n);
}
int main(int argc,char** argv){
    if(argc!=2)return 1;
    std::string root=std::string(argv[1])+"/=RW";
    Plate wheel(512,512);wheel.paint(dial);wheel.save(root+"FACE.PCX",true);
    for(int blocked:{0,1}){
        Plate active(256,256);
        active.paint([&](double x,double y){return sector(x,y,blocked);});
        active.save(root+(blocked?"NO":"ON")+".PCX");
    }
    Plate band(512,64);band.paint(ribbon);band.save(root+"BAND.PCX");
    for(int n=0;n<=16;n++){
        Canvas c;recipe(c,n);
        // Light outline inside the ink silhouette gives gears and dark steel
        // a clear edge against the navy wheel.
        Plate icon(64,64);
        for(int y=0;y<64;y++)for(int x=0;x<64;x++){
            int p=c.pix[y][x];
            if(!p){
                for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)
                    if(x+i>=0 && x+i<64 && y+j>=0 && y+j<64 && c.pix[y+j][x+i])p=cream;
            }
            icon.data[y*64+x]=p;
        }
        icon.save(root+std::to_string(n)+".PCX");
    }
    for(int n=0;n<3;n++){
        Canvas c;badge(c,n);Plate icon(64,64);
        for(int i=0;i<4096;i++)icon.data[i]=c.pix[i/64][i%64];
        icon.save(root+(n==0?"LOCK":n==1?"DONE":"WORN")+".PCX");
    }
}
