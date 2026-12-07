// LA08 R6 separate mounting candidate for 158 x 108 mm physical-interface PCB.
// Four proposed NPTH holes; no physical fit or safety enclosure certification.
part="base";
L=180; W=130; H=42; wall=2.8; floor=3; lid=3;
boardL=158; boardW=108; boardX=(L-boardL)/2; boardY=(W-boardW)/2;
$fn=40;
mounts=[[33,15],[147,15],[17,113],[163,113]];
module base(){
 difference(){
  union(){
   difference(){cube([L,W,H]);translate([wall,wall,floor])cube([L-2*wall,W-2*wall,H]);}
   // Insulating M3 retention proposal, 5.6mm boss OD.
   for(p=mounts)translate([p[0],p[1],floor-.1])cylinder(h=6.1,d=5.6);
   for(x=[5,L-5],y=[5,W-5])translate([x,y,floor-.1])cylinder(h=H-floor+.1,r=4.2);
  }
  // Blind 2.5mm pilots; fastener and material selection pending.
  for(p=mounts)translate([p[0],p[1],floor+1])cylinder(h=6,d=2.5);
  for(x=[5,L-5],y=[5,W-5])translate([x,y,H-9])cylinder(h=10,r=1.35);
  // Eight access apertures, aligned to board terminal centres 12+19*i.
  for(i=[0:7])translate([boardX+12+19*i-6.5,-1,9])cube([13,wall+2,16]);
  // J9 custom UART harness and J10 external supply access; cable fit pending.
  translate([boardX+16-9,W-wall-1,9])cube([18,wall+2,15]);
  translate([boardX+140-6.5,W-wall-1,9])cube([13,wall+2,16]);
  // Provisional side-mounted external selector clearance (6.6 mm pilot).
  translate([L-wall-1,92,25])rotate([0,90,0])cylinder(h=wall+2,d=6.6);
 }
}
module cover(){
 difference(){
  cube([L,W,lid]);
  for(x=[5,L-5],y=[5,W-5])translate([x,y,-1])cylinder(h=lid+2,r=1.65);
  // Screwdriver access above the eight terminals. No ingress protection claim.
  for(i=[0:7])for(dx=[-2.54,2.54])translate([boardX+12+19*i+dx,boardY+7,-1])cylinder(h=lid+2,d=4);
  for(i=[0:9])translate([21+14*i,68,-1])cube([4,18,lid+2]);
 }
}
if(part=="base")base();else if(part=="lid")cover();else {base();translate([0,0,H+2])cover();}
