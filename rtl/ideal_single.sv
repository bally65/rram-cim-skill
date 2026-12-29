// A pin-driven memory test double. Threshold feasibility requires a device model.
module ideal_single #(parameter D=6) (
 input wire [31:0] a,b,
 input wire [15:0] dac,x0,x1,
 input wire [3:0] group,
 input wire [7:0] dn,dp,
 input wire rb,zero,active,phase,e0,e1,
 output reg [7:0] qout);
localparam R=3*D+1,N=2*D;
wire [7:0] write_low=dn,write_high=~dp;
wire [N-1:0] code=dac[N-1:0];
wire [2*R-1:0] wordline,topdrive;
wire az=active&&!phase,azb=!az,off=!active,tr=phase;
genvar jx;
generate
 for(jx=0;jx<R;jx=jx+1)begin: drive
  assign wordline[2*jx+:2]={b[jx],a[jx]};
  if(jx<D)assign topdrive[2*jx+:2]={e1,e0};
  else if(jx==D)assign topdrive[2*jx+:2]={active,1'b0};
  else assign topdrive[2*jx+:2]={x1[jx-D-1],x0[jx-D-1]};
 end
endgenerate
reg [7:0] side0[0:4*R-1],side1[0:4*R-1];
integer fault=0, pulse_clocks=0, reads=0,burns=0;
integer row,lane,maskcol,active_rows,i,j,k,ridx,thr,number,addr,old0,old1;
reg [7:0] a0,a1;
always @(negedge tb.clk) begin
 if(tb.rst_n) begin
  maskcol=-1;
  for(k=0;k<4;k=k+1)if(group[k])maskcol=k;
  if((|wordline) && (zero||!rb))begin
   if(maskcol<0 || $countones(group)!=1 || (write_low^write_high)!==8'hff)$fatal(1,"bad write access");
   active_rows=0;
   for(row=0;row<R;row=row+1)begin
    ridx=4*row+maskcol;
    if(wordline[2*row]||wordline[2*row+1])active_rows=active_rows+1;
    if(wordline[2*row])begin
     if(!rb)side0[ridx]=0;
     else side0[ridx]=side0[ridx]|write_high;
    end
    if(wordline[2*row+1])begin
     if(!rb)side1[ridx]=0;
     else side1[ridx]=side1[ridx]|write_high;
    end
    if(fault!=0&&ridx==0)side0[0][0]=0;
   end
   if(active_rows!=1)$fatal(1,"write row overlap %0d",active_rows);
   pulse_clocks=pulse_clocks+1;
  end
  if(tr && !off)begin
   if(az || !azb || $countones(group)!=1 || $countones(code)!=1)$fatal(1,"bad aperture");
   reads=reads+1;
   for(j=0;j<N;j=j+1)if(code[j])thr=j+1;
   active_rows=0;addr=-1;
   for(i=0;i<R;i=i+1)if(wordline[2*i]||wordline[2*i+1])begin
    if(i>D && (wordline[2*i]!==wordline[2*i+1]||topdrive[2*i]===topdrive[2*i+1]))$fatal(1,"invalid complementary read");
    active_rows=active_rows+1;addr=i;
   end
   if(active_rows==2)begin
    if(!wordline[2*D] || wordline[2*D+1] || topdrive[2*D] || !topdrive[2*D+1])$fatal(1,"reference line");
    if(side0[4*D+maskcol]!==8'hff || side1[4*D+maskcol]!==0)$fatal(1,"reference state");
    if($countones(wordline)!=2)$fatal(1,"unpaired selection");
    if(thr!=((D==8)?3:2) && thr!=((D==6)?3:4) && thr!=((D==8)?6:5))$fatal(1,"input threshold");
    for(i=0;i<D;i=i+1)begin
     if(wordline[2*i])begin
      if(!topdrive[2*i] || topdrive[2*i+1])$fatal(1,"first side drive");
      qout=side0[4*i+maskcol];
     end
     if(wordline[2*i+1])begin
      if(topdrive[2*i] || !topdrive[2*i+1])$fatal(1,"second side drive");
      qout=side1[4*i+maskcol];
     end
    end
   end else if(active_rows==1)begin
    if(addr<D||!wordline[2*addr]||!wordline[2*addr+1])$fatal(1,"invalid paired read");
    a0=side0[4*addr+maskcol];a1=side1[4*addr+maskcol];
    for(lane=0;lane<8;lane=lane+1)begin
     if(a0[lane]!==a1[lane])qout[lane]=a1[lane];
     else qout[lane]=(thr<=N/2);
    end
   end else begin
    if(active_rows!=N)$fatal(1,"bad MAC active length %0d",active_rows);
    for(lane=0;lane<8;lane=lane+1)begin
     number=0;
     for(i=R-N;i<R;i=i+1)begin
      a0=side0[4*i+maskcol];a1=side1[4*i+maskcol];
      if(a0[lane]===a1[lane])$fatal(1,"state invalid during MAC");
      if((a0[lane]&&topdrive[2*i])||(a1[lane]&&topdrive[2*i+1]))number=number+1;
     end
     qout[lane]=number>=thr;
    end
   end
  end
 end
end
endmodule

module tt_um_bitlm(input wire [7:0] ui_in,uio_in,output wire [7:0] uo_out,uio_out,uio_oe,
 input wire clk,rst_n,ena);
localparam D=DEMO_D;
assign uio_out=0;
assign uio_oe=0;
wire [31:0] a,b;
wire [15:0] x0,x1,dac;
wire [7:0] q,dp,dn;
wire [3:0] sel;
wire active,phase,resetb,zero,e0,e1;
generate
 if(D==6)begin: path6
  assign e0=x0[12];
  assign e1=x1[12];
  rwctrl_single6 ctl(.*);
 end else if(D==7)begin: path7
  rwctrl_single7 ctl(.*);
 end else begin: path8
  rwctrl_single8 ctl(.*);
 end
endgenerate
ideal_single #(.D(D)) mx(.rb(resetb),.group(sel),.qout(q),.*);
endmodule
