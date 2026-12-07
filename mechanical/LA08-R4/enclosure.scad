// LA08 R4 provisional case for 158 x 108 mm physical-interface PCB.
// No actual fit or mounting hole verification; not a certified safety enclosure.
part="base";
L=180; W=130; H=42; wall=2.8; floor=3; lid=3;
boardL=158; boardW=108; boardX=(L-boardL)/2; boardY=(W-boardW)/2;
$fn=40;
module base(){
 difference(){
  union(){
   difference(){cube([L,W,H]);translate([wall,wall,floor])cube([L-2*wall,W-2*wall,H]);}
   // Flat board supports. No mounting hole is assumed in the current PCB.
   for(x=[boardX+4,boardX+boardL-4],y=[boardY+4,boardY+boardW-4])translate([x,y,floor-.1])cylinder(h=6.1,r=4);
   for(x=[5,L-5],y=[5,W-5])translate([x,y,floor-.1])cylinder(h=H-floor+.1,r=4.2);
  }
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
