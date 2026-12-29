// Checked only at clock boundaries. The circuit-level release uses the layout.
module ideal_array #(parameter D=4)(
 input wire [31:0] a,b,input wire [15:0] dac,x0,x1,
 input wire [3:0] sel,input wire [7:0] dp,dn,
 input wire active,phase,rb,zero,output reg [7:0] q);
localparam N=2*D, R=4*D;
reg [7:0] side0[0:4*R-1],side1[0:4*R-1];
integer fault=0, pulse_clocks=0;
integer row, lane, k, threshold, selected, score, address, group;
always @(negedge tb.clk) begin
 if(tb.rst_n)begin
   group=-1;
   for(k=0;k<4;k=k+1) if(sel[k])group=k;
   if((|a || |b) && (zero || !rb))begin
     if(group<0 || $countones(sel)!=1 || (dn ^ ~dp)!==8'hff)$fatal(1,"invalid write condition");
     selected=0;
     for(row=0;row<R;row=row+1)begin
       address=4*row+group;
       if(a[row]||b[row])selected=selected+1;
       if(a[row])side0[address]=!rb ? 0 : (side0[address]|~dp);
       if(b[row])side1[address]=!rb ? 0 : (side1[address]|~dp);
       if(fault && address==0)side1[0][0]=0;
     end
     if(selected!=1)$fatal(1,"write row overlap");
     pulse_clocks=pulse_clocks+1;
   end
   if(active && phase)begin
     if($countones(sel)!=1 || $countones(dac)!=1)$fatal(1,"invalid aperture");
     for(k=0;k<N;k=k+1)if(dac[k])threshold=k+1;
     if(a!==b)$fatal(1,"unbalanced read");
     if($countones(a)==1)begin
       for(row=0;row<R;row=row+1)if(a[row])address=4*row+group;
       for(lane=0;lane<8;lane=lane+1)begin
         if(side0[address][lane]!==side1[address][lane])q[lane]=side1[address][lane];
         else q[lane]=(threshold<=N/2);
       end
     end else begin
       if($countones(a)!=N || (a>>(R-N))!=((1<<N)-1))$fatal(1,"invalid matrix word lines");
       for(lane=0;lane<8;lane=lane+1)begin
         score=0;
         for(row=R-N;row<R;row=row+1)begin
           address=4*row+group;
           if(side0[address][lane]===side1[address][lane])$fatal(1,"invalid weight pair");
           if(x0[row-R+N]===x1[row-R+N])$fatal(1,"invalid activation");
           if((side0[address][lane] && x0[row-R+N]) || (side1[address][lane] && x1[row-R+N]))score=score+1;
         end
         q[lane]=(score>=threshold);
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
wire active,phase,resetb,zero;
rwctrl #(.D(D),.PACK(D>4)) ctl(.*);
ideal_array #(.D(D)) mx(.rb(resetb),.*);
endmodule
