"""Generate a 1x1 Tiny Tapeout floorplan and a digital shell around the analog GDS."""

import json
import shutil
import re
from pathlib import Path

import gdstk as gd


def ewidth(d):
    return 4 if d <= 4 else 8


def lefinfo(name, info, path):
    w, h = info["w"], info["h"]
    out = f"""VERSION 5.7 ;
DIVIDERCHAR "/" ;
BUSBITCHARS "[]" ;
MACRO {name}
 CLASS BLOCK ;
 FOREIGN {name} 0 0 ;
 ORIGIN 0 0 ;
 SIZE {w:.3f} BY {h:.3f} ;
 SYMMETRY X Y ;
"""
    for n, q in info["ports"].items():
        use = {"VGND": "GROUND", "VPWR": "POWER"}.get(n, "SIGNAL")
        out += f" PIN {n}\n  DIRECTION {q['direction']} ;\n  USE {use} ;\n"
        for layer, *coords in q["shapes"]:
            out += (
                f"  PORT\n   LAYER met{layer[1:]} ;\n   RECT "
                + " ".join(f"{x:.3f}" for x in coords)
                + " ;\n  END\n"
            )
        out += f" END {n}\n"
    out += " OBS\n"
    for layer in ["li1", "met1", "met2", "met3", "met4"]:
        out += f"  LAYER {layer} ;\n"
        if layer == "met4":
            # Account for all upper MIM contact connections, but leave unrelated M4 tracks open.
            c = gd.read_gds(f"cells/{name}.gds").top_level()[0]
            for p in c.get_polygons(layer=71, datatype=20):
                out += (
                    "   RECT "
                    + " ".join(f"{r:.3f}" for pair in p.bounding_box() for r in pair)
                    + " ;\n"
                )
        elif layer == "met3":
            # Protect internal M3 conductors where they extend beyond the solid
            # central blockage into the row-pin channels. The top edge has no
            # M3 signal pins. Keep the supply and bias wiring fully covered.
            top_start = (
                max(
                    rect[4]
                    for port, signal in info["ports"].items()
                    if port not in ("VGND", "VPWR")
                    for rect in signal["shapes"]
                    if rect[0] == "m3"
                )
                + 0.36
            )
            out += f"   RECT 0.0 {top_start:.3f} {w:.3f} {h:.3f} ;\n"
            # Access restricted to boundary rows and power strips.
            if name.startswith("slim"):
                out += f"   RECT 0.0 0.0 {w - 1.42:.3f} 2.15 ;\n   RECT {w - 20:.3f} 1.42 {w:.3f} 1.92 ;\n   RECT 1.4 3.31 {w - 1.42:.3f} {h:.3f} ;\n"
                continue
            out += f"   RECT 0 0 {w:.3f} 0.600 ;\n   RECT 0.06 2.01 {w:.3f} 2.65 ;\n"
            out += f"   RECT 1.4 0.6 {w - 1.44:.3f} 2.04 ;\n   RECT 1.4 4.02 {w - 1.44:.3f} {h:.3f} ;\n"
        else:
            out += f"   RECT 0 0 {w:.3f} {h - (1.6 if layer == 'met2' else 0):.3f} ;\n"
    out += f" END\nEND {name}\n"
    (path / "macro.lef").write_text(out)


def mk_lib(name, info, path):
    header = """library(rw_mem) {
 delay_model : table_lookup;
 time_unit : "1ns";
 voltage_unit : "1V";
 current_unit : "1mA";
 capacitive_load_unit(1,pf);
 input_threshold_pct_fall : 50;input_threshold_pct_rise : 50;
 output_threshold_pct_fall : 50;output_threshold_pct_rise : 50;
 slew_lower_threshold_pct_rise : 20;slew_upper_threshold_pct_rise : 80;
 slew_lower_threshold_pct_fall : 20;slew_upper_threshold_pct_fall : 80;
"""
    s = header + f"cell ({name}) {{\n  area : {info['w'] * info['h']:.5f};\n"
    s += "  dont_use : true; dont_touch : true; interface_timing : true;\n  pg_pin (VPWR) {pg_type : primary_power; voltage_name : VPWR;}\n  pg_pin (VGND) {pg_type : primary_ground; voltage_name : VGND;}\n"
    for pin, v in info["ports"].items():
        if pin in ["VPWR", "VGND"]:
            continue
        if v["direction"] == "OUTPUT":
            # Nominal transfer-to-data interface. Actual sample windows are checked in SPICE.
            s += f" pin ({pin}) {{ direction : output; max_capacitance : 0.12;\n"
            s += '  timing () { related_pin : "tr"; timing_type : combinational;timing_sense : non_unate;cell_rise(scalar) {values ("9.0");} cell_fall(scalar) {values ("9.0");} rise_transition(scalar) {values ("0.20");} fall_transition(scalar) {values ("0.20");}}}\n'
        else:
            capacitance = (
                0.074
                if pin.startswith("ga")
                else 0.025
                if pin.startswith("en")
                else 0.065
                if pin.startswith(("sel", "sez"))
                else {
                    "tr": 0.042,
                    "az": 0.080,
                    "azb": 0.048,
                    "off": 0.066,
                    "zero": 0.25,
                    "rb": 0.43,
                }.get(pin, 0.010)
            )
            s += f" pin ({pin}) {{direction: input; capacitance : {capacitance:g};max_transition: 2.0;}}\n"
    (path / "macro.lib").write_text(s + "}\n}\n")


def wrapper(name, info, d, path):
    net = []
    pins = []
    for k, v in info["ports"].items():
        if k in ["VGND", "VPWR"]:
            continue
        pins.append(v["direction"].lower() + " wire " + k)
        if k.startswith("ga"):
            j = int(k[2:])
            wire = ("a" if j % 2 == 0 else "b") + f"[{j // 2}]"
        elif k.startswith("en"):
            j = int(k[2:])
            i = j // 2 - (len(info["contacts"]) // 64 - 2 * d)
            wire = f"x{j % 2}[{i}]" if i >= 0 else ("1'b0" if j % 2 == 0 else "active")
        elif k in ["rb", "zero", "tr", "az", "off", "azb"]:
            wire = k
        else:
            base, k0 = re.fullmatch(r"([a-z]+)([0-9]+)", k).groups()
            wire = f"{base}[{k0}]"
        net.append(f".{k}({wire})")
    bb = f"(* blackbox *) module {name}(" + ",\n".join(pins) + ");\nendmodule\n"
    for ff in ("clkbuf_8", "clkbuf_4", "clkbuf_16", "dlygate4sd3_1", "buf_4", "buf_8", "buf_16"):
        bb += f"(* blackbox *) module sky130_fd_sc_hd__{ff}(input A,output X); endmodule\n"
    for ff in ("inv_8", "inv_4", "inv_16"):
        bb += f"(* blackbox *) module sky130_fd_sc_hd__{ff}(input A,output Y); endmodule\n"
    (path / "black.v").write_text(bb)
    txt = """module tt_um_bitlm(input wire [7:0] ui_in,uio_in,output wire [7:0] uo_out,uio_out,uio_oe,input wire clk,rst_n,ena);
assign uio_out=8'b0;
assign uio_oe=8'b0;
wire [31:0] a,b;
wire [15:0] dac,x0,x1;
wire [7:0] q,dp,dn;
wire [3:0] sel,sez;
wire rb,zero,active,phase,az,tr,azb,off;
assign sez=~sel;
rwctrl #(.D(DVALUE)) ctl (.clk(clk),.rst_n(rst_n),.ena(ena),.ui_in(ui_in),.uio_in(uio_in),.uo_out(uo_out),.q(q),.a(a),.b(b),.x0(x0),.x1(x1),.dac(dac),.sel(sel),.dp(dp),.dn(dn),.resetb(rb),.zero(zero),.active(active),.phase(phase));
wire azraw=active && !phase;
wire trlate;
(* keep *) sky130_fd_sc_hd__clkbuf_8 azdrive(.A(azraw),.X(az));
(* keep *) sky130_fd_sc_hd__inv_8 azbdrive(.A(azraw),.Y(azb));
(* keep *) sky130_fd_sc_hd__dlygate4sd3_1 gap(.A(phase),.X(trlate));
(* keep *) sky130_fd_sc_hd__clkbuf_8 trdrive(.A(trlate),.X(tr));
assign off=~active;
""".replace("DVALUE", str(d))
    if name.startswith(("pack", "slim")):
        txt = txt.replace(f".D({d})", f".D({d}),.PACK(1)")
    txt += f"(* keep *) {name} mx (\n" + ",\n".join(net) + "\n);\nendmodule\n"
    (path / "top.sv").write_text(txt)
    (path / "macro.cdl").write_text(
        ".SUBCKT " + name + " " + " ".join(info["ports"]) + "\n.ENDS " + name + "\n"
    )


def generate(d, variant=None, x=32.20, pad=2, yp=0, name=None):
    name = name or "ram" + str(d)
    info = json.loads(Path("cells/" + name + ".json").read_text())
    variant = variant or "v" + str(d)
    path = Path("stage") / variant
    path.mkdir(exist_ok=True)
    y = 2.72 + 2.72 * yp
    w, h = info["w"], info["h"]
    assert y + h <= 108.80 + 0.0001 and x + w <= 158.24
    lefinfo(name, info, path)
    mk_lib(name, info, path)
    wrapper(name, info, d, path)
    shutil.copyfile("cells/" + name + ".gds", path / "macro.gds")

    # Cut the rows explicitly, reserving separation to standard active regions.
    def cut(m):
        i = int(m[1])
        ys = int(m[2])
        orient = m[3]
        if i < yp or i >= yp + round(h / 2.72):
            return m[0]
        left = round((x - 2.76) / 0.46) - pad
        right = round((x + w - 2.76) / 0.46) + pad
        assert min(left, 338 - right) > 0
        return f"ROW ROW_{i}_A unithd 2760 {ys} {orient} DO {left} BY 1 STEP 460 0 ;\nROW ROW_{i}_B unithd {2760 + 460 * right} {ys} {orient} DO {338 - right} BY 1 STEP 460 0 ;"

    (path / "tile.def").write_text(
        re.sub(
            r"ROW ROW_(\d+) unithd 2760 (\d+) (\w+) DO 338 BY 1 STEP 460 0 ;",
            cut,
            Path("tile.def").read_text(),
        )
    )
    (path / "loc.tcl").write_text(
        f"place_inst -name mx -location {{{x:.3f} {y:.3f}}} -orientation R0 -status FIRM\n"
    )
    data = dict(
        d=d,
        macro=name,
        run=variant,
        w=w,
        h=h,
        x=x,
        y=y,
        pad=pad,
        free=155.48 * 106.08 - (w + pad * 0.92) * h,
    )
    (path / "plan.json").write_text(json.dumps(data, indent=2))
    print(data, flush=True)
