`timescale 1ns/1ps
module tb;
reg [7:0] ui_in=0,uio_in=0;
reg clk=0,rst_n=0,ena=1;
wire [7:0] uo_out,uio_oe,uio_out;
wire VPWR=1,VGND=0;
localparam BYTES=4*ROW_COUNT;
tt_um_bitlm dut(.*);
always #10 clk=~clk;
reg [7:0] image[0:BYTES-1];reg [4:0] pred[0:1023];
integer count=0,writes=0,rawreads=0,i,j,k,token,pc,cyc,pair,first,pass=0,cycle_sum=0,min_cycle=200,max_cycle=0;
task automatic tick;
 begin @(negedge clk);#1;count=count+1;end
endtask
task automatic send(input integer u,input integer v);
 begin ui_in=u;uio_in=v;tick();ui_in=0;uio_in=0;end
endtask
task automatic finish_cmd(input integer fail);
 integer timer;
 begin
  timer=0;
  while(uo_out[7]!==1 && timer<15000)begin tick();timer=timer+1;end
  if(uo_out[7:5]!==(fail?3'b111:3'b110))$fatal(1,"bad status %h fail=%d timer=%d",uo_out,fail,timer);
  tick();if(uo_out[6]!==0)$fatal(1,"unexpected busy");
 end
endtask
task automatic put(input integer a,input integer d);
 begin send(128+a,d);finish_cmd(0);writes=writes+1;end
endtask
task automatic get(input integer a,input integer expected);
 begin
  send(32,a);tick();tick();
  if(uo_out!==expected[7:0])$fatal(1,"readback %0d expected=%02x got=%02x",a,expected,uo_out);
  rawreads=rawreads+1;tick();
 end
endtask
task automatic expect_prediction(input integer p,input integer auto_mode);
 integer guard;
 begin
  guard=0;
  while(uo_out[7]!==1 && guard<96)begin tick();guard=guard+1;end
  if(uo_out!=={3'b110,pred[p]})$fatal(1,"wrong y at %0d expected=%d out=%d",p,pred[p],uo_out);
  cyc=count-pc;
  if(!auto_mode)begin
   cycle_sum=cycle_sum+cyc;
   if(cyc<min_cycle)min_cycle=cyc;
   if(cyc>max_cycle)max_cycle=cyc;
   $display("PAIR %0d %0d %0d",p,uo_out[4:0],cyc);
  end
  pass=pass+1;
 end
endtask
initial begin
 $readmemh("image.hex",image);$readmemh("pred.hex",pred);
 repeat(3)tick();rst_n=1;tick();
 if(uio_oe!==0||uio_out!==0)$fatal(1,"bidirectional drive");
 // Width reset defaults to sixteen clocks. Then set to a single (host-stretchable) pulse.
 if(BYTES==96)begin
  for(i=BYTES;i<BYTES+4;i=i+1)begin put(i,0);get(i,0);end
 end else for(i=0;i<4;i=i+1)begin send(4,i);finish_cmd(0);end
 put(0,8'h5a);get(0,8'h5a);
 if(dut.mx.pulse_clocks!==224)$fatal(1,"default length");
 send(8,0);finish_cmd(0);
 send(16,0);finish_cmd(0);
 for(i=0;i<BYTES;i=i+1)get(i,0);
 for(j=0;j<4;j=j+1)begin
  for(i=0;i<BYTES;i=i+1)put(i,(i*37+j*91) & 255);
  for(i=0;i<BYTES;i=i+1)get(i,(i*37+j*91)&255);
 end
 for(i=0;i<256;i=i+1)begin
  put(0,i);get(0,i);get(4,(4*37+3*91)&255);
 end
 for(i=0;i<BYTES;i=i+1)get(i,i==0?255:((i*37+3*91)&255));
 // A stuck branch must be reported even on the second attempt.
 dut.mx.fault=1;first=dut.mx.pulse_clocks;send(128,255);finish_cmd(1);
 if(dut.mx.pulse_clocks-first!=4)$fatal(1,"retry count");dut.mx.fault=0;
 if(BYTES<128)begin send(128+BYTES,8'hff);finish_cmd(1);
  send(128+BYTES+4,0);finish_cmd(1);if(BYTES==96)get(BYTES,0);end
 for(i=0;i<BYTES;i=i+1)put(i,image[i]);
 for(i=0;i<BYTES;i=i+1)get(i,image[i]);
 for(k=0;k<1024;k=k+1)begin
  pc=count;send(64+k/32,k%32);expect_prediction(k,0);tick();
 end
 pair=648;pc=count;send(96+20,8);
 for(token=0;token<256;token=token+1)begin
  if(token)begin pc=count;tick();end
  expect_prediction(pair,1);pair=32*(pair%32)+pred[pair];
 end
 rst_n=0;repeat(3)tick();rst_n=1;
 for(i=0;i<BYTES;i=i+1)get(i,image[i]);
 $display("PASS bytes=%0d writes=%0d readbacks=%0d stuck_fault=1 predictions=%0d cycle_sum=%0d min=%0d max=%0d",BYTES,writes,rawreads,pass,cycle_sum,min_cycle,max_cycle);
 $finish;
end
endmodule
