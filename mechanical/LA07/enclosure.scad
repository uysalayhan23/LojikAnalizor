// LA07 R2 provisional enclosure, mm. Not a production fit or electrical barrier.
// Export with openscad -D 'part="base"' -o base.stl enclosure.scad
part="base";
L=180; W=88; H=36; wall=2.8; floor=3; lid=3;
// Assumed 158 x 66 mm board, holes at 4 mm from corners.
boardL=158; boardW=66; boardX=(L-boardL)/2; boardY=(W-boardW)/2;
$fn=40;
module base(){
 difference(){
  union(){
   difference(){cube([L,W,H]);translate([wall,wall,floor])cube([L-2*wall,W-2*wall,H]);}
   for(x=[boardX+4,boardX+boardL-4],y=[boardY+4,boardY+boardW-4])translate([x,y,floor-.1])cylinder(h=6.1,r=4);
   for(x=[5,L-5],y=[5,W-5])translate([x,y,floor-.1])cylinder(h=H-floor+.1,r=4.2);
  }
  for(x=[boardX+4,boardX+boardL-4],y=[boardY+4,boardY+boardW-4])translate([x,y,floor+1])cylinder(h=6,r=1.5);
  for(x=[5,L-5],y=[5,W-5])translate([x,y,H-9])cylinder(h=10,r=1.35);
  // Eight terminal access openings. Exact terminals and USB cable not selected.
  for(i=[0:7])translate([14+19*i,-1,9])cube([13,wall+2,13]);
  translate([L-12,W- wall-1,9])cube([8,wall+2,12]);
  translate([-1,W-27,9])cube([wall+2,15,12]);
 }
}
module cover(){
 difference(){
  cube([L,W,lid]);
  for(x=[5,L-5],y=[5,W-5])translate([x,y,-1])cylinder(h=lid+2,r=1.65);
  // ventilation only, not ingress rated; do not use on energized machinery.
  for(i=[0:9])translate([21+14*i,35,-1])cube([4,18,lid+2]);
 }
}
if(part=="base")base();else if(part=="lid")cover();else {base();translate([0,0,H+2])cover();}
