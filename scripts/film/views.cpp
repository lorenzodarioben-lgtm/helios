// Presentation camera for the film: links the unmodified renderer (src/core.cpp) and asks it for views
// the command line does not expose. It moves the camera or enlarges part of the frame; geometry,
// materials, lights and sampling are exactly those of make_scene() and render_tile().
//
//   views --scene reflective --virtual 1920x1080 --window 0,0,1920,1080 --spp 64 --out view.ppm
//         [--from x,y,z] [--at x,y,z] [--fov degrees] [--seed 42] [--depth 8] [--threads 8]
//   views --list shots.txt      one set of the options above per line
//
// --virtual is the size of the complete picture and --window the part of it that is rendered, so
// "--virtual 30720x17280 --window ..." is a true optical enlargement, not a scaled-up image.
#include "helios/core.hpp"
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <thread>
#include <vector>

using namespace helios;
namespace {
struct Shot {
  std::string scene="reflective",out;
  int vw=1920,vh=1080,x=0,y=0,w=1920,h=1080,spp=64,depth=8,threads=8;
  std::uint64_t seed=42;
  bool has_from=false,has_at=false;
  Vec3 from,at;
  double fov=0;
};
Vec3 vec(const std::string& s) {
  Vec3 v;
  if(std::sscanf(s.c_str(),"%lf,%lf,%lf",&v.x,&v.y,&v.z)!=3) throw std::invalid_argument("expected x,y,z: "+s);
  return v;
}
Shot parse(const std::vector<std::string>& a) {
  Shot s;
  for(std::size_t i=0;i+1<a.size();i+=2) {
    const std::string &k=a[i],&v=a[i+1];
    if(k=="--scene") s.scene=v;
    else if(k=="--out") s.out=v;
    else if(k=="--virtual") {if(std::sscanf(v.c_str(),"%dx%d",&s.vw,&s.vh)!=2) throw std::invalid_argument("bad --virtual");}
    else if(k=="--window") {if(std::sscanf(v.c_str(),"%d,%d,%d,%d",&s.x,&s.y,&s.w,&s.h)!=4) throw std::invalid_argument("bad --window");}
    else if(k=="--spp") s.spp=std::stoi(v);
    else if(k=="--depth") s.depth=std::stoi(v);
    else if(k=="--threads") s.threads=std::stoi(v);
    else if(k=="--seed") s.seed=std::stoull(v);
    else if(k=="--from") {s.from=vec(v);s.has_from=true;}
    else if(k=="--at") {s.at=vec(v);s.has_at=true;}
    else if(k=="--fov") s.fov=std::stod(v);
    else throw std::invalid_argument("unknown option "+k);
  }
  if(s.out.empty()||a.size()%2) throw std::invalid_argument("every option takes a value and --out is required");
  if(s.x<0||s.y<0||s.w<1||s.h<1||s.x+s.w>s.vw||s.y+s.h>s.vh) throw std::invalid_argument("window outside the virtual picture");
  return s;
}
void render(const Shot& s) {
  if(std::ifstream(s.out).good()) return;  // finished frames are kept, so a long sequence can resume
  Scene scene=make_scene(s.scene);
  if(s.has_from) scene.camera_from=s.from;
  if(s.has_at) scene.camera_at=s.at;
  if(s.fov>0) scene.fov=s.fov;
  const Camera camera(scene,s.vw,s.vh);
  RenderConfig cfg;
  cfg.width=s.vw;cfg.height=s.vh;cfg.spp=s.spp;cfg.max_depth=s.depth;cfg.seed=s.seed;
  std::vector<Tile> tiles=make_tiles(s.w,s.h,32);
  std::vector<std::uint8_t> image(static_cast<std::size_t>(s.w)*static_cast<std::size_t>(s.h)*3);
  std::atomic<std::size_t> next{0};
  std::vector<std::thread> pool;
  for(int t=0;t<s.threads;++t) pool.emplace_back([&] {
    for(std::size_t i=next++;i<tiles.size();i=next++) {
      const Tile& local=tiles[i];
      const Tile world{local.id,local.x0+s.x,local.y0+s.y,local.x1+s.x,local.y1+s.y};
      place_tile(image,s.w,local,render_tile(scene,camera,cfg,world,1).rgb);
    }
  });
  for(auto& t:pool) t.join();
  write_ppm(s.out+".part",s.w,s.h,image);
  std::remove(s.out.c_str());
  if(std::rename((s.out+".part").c_str(),s.out.c_str())) throw std::runtime_error("cannot rename "+s.out);
  std::cout<<s.out<<std::endl;
}
}
int main(int argc,char** argv) {
  try {
    std::vector<std::string> args(argv+1,argv+argc);
    if(args.size()==2&&args[0]=="--list") {
      std::ifstream in(args[1]);
      if(!in) throw std::runtime_error("cannot open "+args[1]);
      for(std::string line;std::getline(in,line);) {
        std::istringstream words(line);
        std::vector<std::string> a;
        for(std::string w;words>>w;) a.push_back(w);
        if(!a.empty()) render(parse(a));
      }
    } else render(parse(args));
  } catch(const std::exception& e) {std::cerr<<"views: "<<e.what()<<"\n";return 1;}
}
