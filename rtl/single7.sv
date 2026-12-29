// The 0x04 command with uio[1:0] selects and conditions one reference byte.
// 0x10 conditions all four first and then clears all application bytes.
// TiOx read/program controller. ui and uio need only be valid at acceptance.
// ui[7]=1: row-byte write, ui[6:0]=physical byte, uio=data.
// 0x20 read back address uio[6:0]. 0x10 logically erase all bytes.
// 01axxxxx start with x,z=uio[4:0]. a repeats. 0x08 select pulse length (0: 1 tick, 1..15: 16 ticks)
// Each read starts with an analog autozero interval. Two distinct thresholds verify writes.
// uo[7] completion, [6] busy, [5] error, [4:0] character. During a raw read
// uo holds the complete byte, data valid at the documented fixed response cycle.
module rwctrl_single7 #(parameter D=7, parameter PACK=1) (
 input wire clk,rst_n,ena,input wire [7:0] ui_in,uio_in,output wire [7:0] uo_out,
 input wire [7:0] q,output wire [31:0] a,b,output wire [15:0] x0,x1,dac,
 output wire [3:0] sel,output wire [7:0] dp,dn,
 output wire e0,e1,resetb,zero,active,phase
);
localparam N=2*D, ED=((D<=4)||PACK)?4:8, R=4*D;
localparam IDLE=0,PRE=1,ARM=2,FIRE=3,REST=4,SENSE=5,DONE=6,RAWOUT=7;
localparam U=0,V=1,M=2,RAW=3,LO=4,HI=5,EXT_U=6,EXT_V=7,TAIL_U=8,TAIL_V=9;
reg [2:0] state; (* fsm_encoding="none" *) reg [3:0] taskid;
reg [4:0] x,z,winner;
wire [6:0] ptr={x,z[1:0]};

reg [N-1:0] feat;
wire [7:0] data=feat[7:0];
reg [1:0] group,op;
reg [4:0] cursor;
reg ref_mode;
reg strobe,retry,failed,stream,clearing;
reg fast_write;
wire [3:0] width_reg={4{!fast_write}};
wire [3:0] timer=cursor;

wire reading=state==SENSE;
wire writing=state==PRE || state==ARM || state==FIRE || state==REST;
wire busy=state!=IDLE;
wire mat=reading && taskid==M;
wire upath=(taskid==U)||(taskid==EXT_U)||(taskid==TAIL_U);
wire [4:0] letter=upath?x:z;
wire extra=taskid==EXT_U || taskid==EXT_V;
wire last_bit=taskid==TAIL_U || taskid==TAIL_V;
wire emb=taskid==U || taskid==V || extra || last_bit;
wire [4:0] idx=extra?{3'b010,!upath,letter[4]}:last_bit?{4'b0110,!upath}:{2'b00,!upath,letter[4:3]};
wire [1:0] subsel=extra?letter[3:2]:(last_bit?letter[4:3]:letter[2:1]);
wire [3:0] shortpart=letter[0]?q[7:4]:q[3:0];
wire [1:0] pluspart=q>>{letter[1:0],1'b0};
wire [4:0] rowidx=(reading&&emb)?idx:ptr[6:2];
wire [1:0] block=mat?group:(reading&&emb)?subsel:ptr[1:0];
wire single_read=reading&&!mat&&!ref_mode&&rowidx<N;
wire [4:0] threshold=mat?cursor:single_read?(taskid==LO?(D==8?3:2):taskid==HI?(D==8?6:5):4):(taskid==LO?((N+2)/4):taskid==HI?(N-((N+2)/4)+1):D);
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
wire taking_a=reading||(burn&&op!=2);
wire taking_b=reading||(burn&&op!=1);
wire [31:0] normal_a=chosen&{32{!ref_mode&&taking_a}};
wire [31:0] normal_b=chosen&{32{!ref_mode&&taking_b}};
genvar line;
generate
 for(line=0;line<D;line=line+1)begin: single_ended
  assign a[line]=normal_b[2*line];
  assign b[line]=normal_b[2*line+1];
 end
endgenerate
assign a[D]=(ref_mode&&taking_a) | single_read;
assign b[D]=ref_mode&&taking_b;
assign a[D+N:D+1]=normal_a[R-1:N];
assign b[D+N:D+1]=normal_b[R-1:N];
assign a[31:D+N+1]=0;
assign b[31:D+N+1]=0;
assign x0={N{reading}} & (mat ? ~feat:{N{1'b0}});
assign x1={N{reading}} & (mat ? feat:{N{1'b1}});
assign e0=single_read && !rowidx[0];
assign e1=single_read && rowidx[0];
wire [16:0] decision_line=17'd1 << threshold;
assign dac=decision_line[16:1];
wire [3:0] q4=(|q[3:0])?q[3:0]:q[7:4];
wire [1:0] q2=(|q4[1:0])?q4[1:0]:q4[3:2];
wire [2:0] lead={~|q[3:0],~|q4[1:0],~q2[0]};
wire found=|q;
localparam [4:0] ROOT=5'd11;
reg [4:0] next_cursor;
always @* begin
 case(cursor)
  5'd1: next_cursor=found?5'd2:5'd0;
  5'd3: next_cursor=found?5'd5:5'd1;
  5'd5: next_cursor=found?5'd6:5'd4;
  5'd7: next_cursor=found?5'd10:5'd3;
  5'd9: next_cursor=found?5'd0:5'd8;
  5'd10: next_cursor=found?5'd0:5'd9;
  5'd11: next_cursor=found?5'd12:5'd7;
  5'd12: next_cursor=found?5'd13:5'd0;
  5'd13: next_cursor=found?5'd14:5'd0;
  default:next_cursor=0;
 endcase
end
always @(posedge clk)begin
 if(!rst_n)begin
  state<=IDLE;ref_mode<=0;failed<=0;stream<=0;clearing<=0;winner<=0;strobe<=0;
  taskid<=0;op<=0;retry<=0;cursor<=0;fast_write<=0;
 end else case(state)
  IDLE:begin
   ref_mode<=0;failed<=0;strobe<=0;retry<=0;op<=0;clearing<=0;stream<=0;
   if(ena && (ui_in[7] || ui_in==8'h10 || ui_in==8'h04))begin
    {x,z[1:0]}<=ui_in[7]?ui_in[6:0]:ui_in==8'h04 ?{5'b0,uio_in[1:0]}:0;feat[7:0]<=ui_in[7]?uio_in:0;clearing<=ui_in==8'h10;ref_mode<=!ui_in[7];
    if(ui_in[7]&&ui_in[6:2]>=R)begin state<=DONE;failed<=1;end
    else state<=PRE;
   end else if(ena && ui_in==8'h20)begin
    {x,z[1:0]}<=uio_in[6:0];taskid<=RAW;state<=SENSE;
    if(uio_in[7] || uio_in[6:2]>=R)begin state<=DONE;failed<=1;end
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
    U:begin feat[3:0]<=shortpart;taskid<=EXT_U;end
    EXT_U:begin feat[5:4]<=pluspart;taskid<=TAIL_U;end
    TAIL_U:begin feat[6]<=q[letter[2:0]];taskid<=V;end
    V:begin feat[10:7]<=shortpart;taskid<=EXT_V;end
    EXT_V:begin feat[12:11]<=pluspart;taskid<=TAIL_V;end
    TAIL_V:begin feat[13]<=q[letter[2:0]];taskid<=M;group<=0;cursor<=ROOT;winner<=0;end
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
     else if(clearing && ref_mode && ptr==3)begin {x,z[1:0]}<=0;op<=0;retry<=0;ref_mode<=0;state<=PRE;end
     else if(clearing && (ptr!=4*R-1))begin {x,z[1:0]}<=ptr+1'b1;op<=0;retry<=0;state<=PRE;end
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
