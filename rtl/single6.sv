// Independent embedding cells and paired matrix weights for D=6 and PACK=1.
// Addresses 96..99 condition the local reference. Only zero is permitted.
// Write these four bytes or issue a logical clear before the first application write.
// TiOx read/program controller. ui and uio need only be valid at acceptance.
// ui[7]=1: row-byte write, ui[6:0]=physical byte, uio=data.
// 0x20 read back address uio[6:0]. 0x10 logically erase all bytes.
// 01axxxxx start with x,z=uio[4:0]. a repeats. 0x08 select pulse length (0: 1 tick, 1..15: 16 ticks)
// Each read starts with an analog autozero interval. Two distinct thresholds verify writes.
// uo[7] completion, [6] busy, [5] error, [4:0] character. During a raw read
// uo holds the complete byte, data valid at the documented fixed response cycle.
module rwctrl_single6 #(parameter D=6, parameter PACK=1) (
 input wire clk,rst_n,ena,input wire [7:0] ui_in,uio_in,output wire [7:0] uo_out,
 input wire [7:0] q,output wire [31:0] a,b,output wire [15:0] x0,x1,dac,
 output wire [3:0] sel,output wire [7:0] dp,dn,
 output wire resetb,zero,active,phase
);
localparam N=2*D, ED=((D<=4)||PACK)?4:8, R=(PACK?4*D:(2*ED+N));
localparam IDLE=0,PRE=1,ARM=2,FIRE=3,REST=4,SENSE=5,DONE=6,RAWOUT=7;
localparam U=0,V=1,M=2,RAW=3,LO=4,HI=5,EXT_U=6,EXT_V=7;
reg [2:0] state; (* fsm_encoding="none" *) reg [2:0] taskid;
reg [4:0] x,z,winner;
wire [6:0] ptr={x,z[1:0]};

reg [N-1:0] feat;
wire [7:0] data=feat[7:0];
reg [1:0] group,op;
reg [3:0] cursor;
reg strobe,retry,failed,stream,clearing;
reg fast_write;
wire [3:0] width_reg={4{!fast_write}};
wire [3:0] timer=cursor;

wire reading=state==SENSE;
wire writing=state==PRE || state==ARM || state==FIRE || state==REST;
wire busy=state!=IDLE;
wire mat=reading && taskid==M;
wire upath=(taskid==U)||(PACK && taskid==EXT_U);
wire [4:0] letter=upath?x:z;
wire extra=PACK && (taskid==EXT_U||taskid==EXT_V);
wire [4:0] extra_row=8+(upath?0:(D-4))+((D==6)?(letter>>4):0);
wire [1:0] extra_sel=(D==6)?letter[3:2]:letter[4:3];
wire [7:0] highbits=(D==6)?(q>>{letter[1:0],1'b0}):(q>>letter[2:0]);
wire emb=taskid==U || taskid==V || extra;
wire [4:0] eindex=((taskid==U)?0:ED)+((ED==4)?(letter>>3):(letter>>2));
wire [1:0] egroup=(ED==4)?letter[2:1]:letter[1:0];
wire [4:0] rowidx=(reading && emb)?(extra?extra_row:eindex):ptr[6:2];
wire [1:0] block=(mat?group:((reading && emb)?(extra?extra_sel:egroup):ptr[1:0]));
wire [7:0] ef=((ED==4)&&letter[0])? (q>>4) :q;
wire single_read=reading && !mat && rowidx<N;
wire [4:0] threshold=mat?cursor:single_read?(taskid==LO?2:taskid==HI?5:3):(taskid==LO?((N+2)/4):taskid==HI?(N-((N+2)/4)+1):((N+1)/2));
wire both_rst=op==0;
wire first_set=op==1;
wire burn=state==FIRE;
wire parking=state==PRE;
wire [7:0] driven=(both_rst?{8{!burn}}:((first_set?~data:data)&{8{burn}}));
assign resetb=!(writing&&both_rst);
assign zero=!(reading || (writing&&both_rst));
assign active=reading;
assign phase=reading&&strobe;
assign sel=parking?4'hf:((reading||writing)?(4'b1<<block):4'b0);
assign dp=~(driven&{8{writing}});
assign dn=(~driven)&{8{writing}};
wire [31:0] addressed=(32'd1<<rowidx);
localparam [31:0] matrix_rows=({32{1'b1}}>>(32-N))<<(R-N);
wire [31:0] chosen=mat?matrix_rows:addressed;
wire [31:0] normal_a=chosen&{32{reading||(burn&&op!=2)}};
wire [31:0] normal_b=chosen&{32{reading||(burn&&op!=1)}};
// A single datum gets its own selector in both write directions.
// The negative and positive sides of one physical row are independent.
genvar line;
generate
 for(line=0;line<D;line=line+1)begin: single_ended
  assign a[line]=normal_b[2*line];
  assign b[line]=normal_b[2*line+1];
 end
endgenerate
assign a[D]=normal_a[R] | single_read;
assign b[D]=normal_b[R];
assign a[D+N:D+1]=normal_a[R-1:N];
assign b[D+N:D+1]=normal_b[R-1:N];
assign a[31:D+N+1]=0;
assign b[31:D+N+1]=0;
assign x0[N-1:0]={N{reading}} & (mat ? ~feat:{N{1'b0}});
assign x1[N-1:0]={N{reading}} & (mat ? feat:{N{1'b1}});
assign x0[N]=single_read && !rowidx[0];
assign x1[N]=single_read && rowidx[0];
assign x0[15:N+1]=0;
assign x1[15:N+1]=0;
wire [16:0] decision_line=17'd1 << threshold;
assign dac=decision_line[16:1];
wire [3:0] q4=(|q[3:0])?q[3:0]:q[7:4];
wire [1:0] q2=(|q4[1:0])?q4[1:0]:q4[3:2];
wire [2:0] lead={~|q[3:0],~|q4[1:0],~q2[0]};
// Cursor 0 is a leaf. The same flops count programming ticks outside inference.
wire found=|q;
localparam [3:0] ROOT=(D==4)?4'd7:(D==5)?4'd8:4'd9;
reg [3:0] next_cursor;
always @* begin
 if(D==4) begin
  case(cursor)
    4'd1: next_cursor=found ? 4'd2 : 4'd0;
    4'd3: next_cursor=found ? 4'd5 : 4'd1;
    4'd5: next_cursor=found ? 4'd0 : 4'd4;
    4'd6: next_cursor=found ? 4'd0 : 4'd3;
    4'd7: next_cursor=found ? 4'd8 : 4'd6;
    default: next_cursor=4'd0;
  endcase
 end
 else if(D==5) begin
  case(cursor)
    4'd1: next_cursor=found ? 4'd2 : 4'd0;
    4'd3: next_cursor=found ? 4'd5 : 4'd1;
    4'd5: next_cursor=found ? 4'd6 : 4'd4;
    4'd7: next_cursor=found ? 4'd0 : 4'd3;
    4'd8: next_cursor=found ? 4'd9 : 4'd7;
    4'd9: next_cursor=found ? 4'd10 : 4'd0;
    default: next_cursor=4'd0;
  endcase
 end
 else if(D==6) begin
  case(cursor)
    4'd2: next_cursor=found ? 4'd3 : 4'd1;
    4'd4: next_cursor=found ? 4'd6 : 4'd2;
    4'd6: next_cursor=found ? 4'd7 : 4'd5;
    4'd8: next_cursor=found ? 4'd0 : 4'd4;
    4'd9: next_cursor=found ? 4'd10 : 4'd8;
    4'd10: next_cursor=found ? 4'd11 : 4'd0;
    4'd11: next_cursor=found ? 4'd12 : 4'd0;
    default: next_cursor=4'd0;
  endcase
 end
 else next_cursor=4'd0;
end
always @(posedge clk)begin
 if(!rst_n)begin
  state<=IDLE;failed<=0;stream<=0;clearing<=0;winner<=0;strobe<=0;
  taskid<=0;op<=0;retry<=0;cursor<=0;fast_write<=0;
 end else case(state)
  IDLE:begin
   failed<=0;strobe<=0;retry<=0;op<=0;clearing<=0;stream<=0;
   if(ena && (ui_in[7] || ui_in==8'h10))begin
    {x,z[1:0]}<=ui_in[7]?ui_in[6:0]:7'd96;feat[7:0]<=ui_in[7]?uio_in:0;clearing<=!ui_in[7];
    if(ui_in[7]&&(ui_in[6:2]>R || (ui_in[6:2]==R && |uio_in)))begin state<=DONE;failed<=1;end
    else state<=PRE;
   end else if(ena && ui_in==8'h20)begin
    {x,z[1:0]}<=uio_in[6:0];taskid<=RAW;state<=SENSE;
    if(uio_in[6:2]>R || uio_in[7])begin state<=DONE;failed<=1;end
   end else if(ena&&ui_in[7:6]==2'b01)begin
    x<=ui_in[4:0];z<=uio_in[4:0];stream<=ui_in[5];state<=SENSE;taskid<=U;
   end else if(ena && ui_in==8'h08)begin fast_write<=uio_in[3:0]==0;state<=DONE;end
  end
  PRE:state<=ARM;
  ARM:begin state<=FIRE;cursor<=width_reg;end
  FIRE:begin if(timer==0)state<=REST;else cursor<=timer-1'b1;end
  REST:begin
   if(op==2)begin state<=SENSE;taskid<=LO;strobe<=0;end
   else begin state<=PRE;op<=op+1'b1;end
  end
  SENSE:begin
   strobe<=~strobe;
   if(strobe)case(taskid)
    U:begin feat[D-1:0]<=ef[D-1:0];taskid<=PACK?EXT_U:V;end
    EXT_U:begin feat[D-1:0]<=((feat[D-1:0]&15)|(highbits<<4));taskid<=V;end
    V,EXT_V:begin
     if(extra)feat[N-1:D]<=((feat[N-1:D]&15)|(highbits<<4));
     else feat[N-1:D]<=ef[D-1:0];
     taskid<=(PACK&&!extra)?EXT_V:M;winner<=0;
     group<=0;cursor<=ROOT;
    end
    M:begin
     if(found)winner<={group,lead};
     if(found || group==3)begin
      if(next_cursor==0)state<=DONE;
      else begin group<=0;cursor<=next_cursor;end
     end else group<=group+1'b1;
    end
    RAW:begin feat[7:0]<=q;state<=RAWOUT;end
    LO,HI:begin
     if(q!=data)begin
      if(retry)begin failed<=1;state<=DONE;end
      else begin retry<=1;op<=0;state<=PRE;end
     end else if(taskid==LO)taskid<=HI;
     else if(clearing && (ptr!=4*R-1))begin {x,z[1:0]}<=(ptr==7'd99)?0:ptr+1'b1;op<=0;retry<=0;state<=PRE;end
     else state<=DONE;
    end
   endcase
  end
  RAWOUT:state<=IDLE;
  DONE:begin
   if(stream && !failed && ena)begin x<=z;z<=winner;taskid<=U;state<=SENSE;strobe<=0;end
   else state<=IDLE;
  end
  default:state<=IDLE;
 endcase
end
assign uo_out=(state==RAWOUT)?data:{state==DONE,busy,failed,winner};
endmodule
