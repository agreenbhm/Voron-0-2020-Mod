"""Cut list, panel sizes and hardware delta for the 2020 conversion -> markdown."""
import sys, os, json, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
import frame2020 as F

OUT = os.path.join(ROOT, "work", "out")


def main(outdir):
    import belts as BL
    global BELT_NEW, BELT_OLD
    BELT_NEW, BELT_OLD = BL.length("A", "new"), BL.length("A", "stock")
    I = index()
    plan = {d["i"]: d for d in json.load(open(os.path.join(OUT, "plan.json")))}
    meta = json.load(open(os.path.join(OUT, "meta.json")))
    rr = json.load(open(os.path.join(outdir, "docs", "parts_report.json")))
    rep, unchanged = rr["exported"], rr["unchanged_stock"]
    L = []
    w = L.append
    w("# Voron 0.2 R1 on 2020 extrusion: cut list and BOM changes\n")
    w("All numbers come from the generated model (`V0.2R1_2020_Master_Assembly.step`). "
      "Anything not listed here is unchanged from the stock V0.2 R1 BOM.\n")
    # ---- extrusions
    w("## Extrusions\n")
    w("### 2020 (new): 6 mm slot, B-type (e.g. Misumi HFS5-2020 or generic 2020)\n")
    w("| Qty | Length (mm) | Use | End machining |")
    w("|---:|---:|---|---|")
    cnt = collections.OrderedDict()
    use = {"Post": ("Frame corner posts", "bottom tapped M5 (foot bolt); blind-joint access holes for the side and front rails (drill 5 mm through the slot at 10 mm from each end, see notes)"),
           "Side bottom": ("Frame side rails, bottom", "both ends tapped M5 (M5 blind joints into the posts)"),
           "Side top": ("Frame side rails, top (carry the Y rails)", "both ends tapped M5 (blind joints into the posts)"),
           "Side upper": ("Upper side rails, sitting on the A/B drive and idler blocks", "both ends tapped M5 (M5x10 through the drive/idler towers)"),
           "Front bottom": ("Front bottom rail", "both ends tapped M5 (blind joints into the front posts)"),
           "Tophat post": ("Tophat posts", "bottom tapped M5 (front two take the M5x10 cam-lock pins), blind-joint access holes at the top"),
           "Tophat side": ("Tophat top ring, sides", "both ends tapped M5"),
           "Tophat rear": ("Tophat top ring, rear", "both ends tapped M5"),
           "Tophat front": ("Tophat top ring, front", "both ends tapped M5"),
           "Rear bottom": ("Rear inner cross rail, bottom (replaces 1515 B)", "both ends tapped M5 (blind joints into the side rails, heads in the side-rail slots)"),
           "Rear top": ("Rear inner cross rail, top, under the A/B motors (replaces 1515 B)", "both ends tapped M5 (blind joints into the side rails)"),
           "Z post": ("Inner Z posts, carry the Z rails (replace 1515 C)", "none; M3 T-nuts for the rails, M5 blind joints from the rear rails"),
           "X beam": ("Gantry X beam (replaces 1515)", "none; clamped by the XY joints (M3 T-nuts in the bottom slot)"),
           "Bed rear": ("Bed frame rear member (replaces 1515)", "none"),
           "Bed arm": ("Bed frame arms (replace 1515)", "both ends tapped M5 (M5x10 blind joint into the rear member, M5x12 through the bed front)")}
    for nm, Ln, _ in F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members():
        key = re.sub(r" (RR|RL|FR|FL|R|L)$", "", nm)
        cnt.setdefault((key, Ln), 0)
        cnt[(key, Ln)] += 1
    tot = 0.0
    for (key, Ln), q in cnt.items():
        u, m = use.get(key, (key, ""))
        w(f"| {q} | {Ln:g} | {u} | {m} |")
        tot += q * Ln
    w(f"\nTotal 2020: **{tot/1000:.2f} m** ({sum(cnt.values())} pieces; the frame alone without the tophat is "
      f"{sum(q*Ln for (k,Ln),q in cnt.items() if not k.startswith('Tophat'))/1000:.2f} m).\n")
    # ---- frame geometry
    w("## Frame geometry\n")
    w("| | Stock 1515 | 2020 conversion |")
    w("|---|---:|---:|")
    w("| Outer footprint (frame) | 230 x 230 mm | 240 x 240 mm |")
    w("| Interior between perimeter extrusions | 200 x 200 mm | 200 x 200 mm (unchanged) |")
    w("| Corner posts | 200 mm | 202.5 mm |")
    w("| Frame height, bottom rail underside to upper-rail top | 248 mm | 255.5 mm |")
    w("| Overall height incl. tophat | 328.35 mm | 340.85 mm |")
    w("| Tophat posts | 80 mm | 85 mm |")
    w("| Build volume | 120 x 120 x 120 | 120 x 120 x 120 (verified by the motion sweep at all travel extremes) |")
    w("| Extrusions | all 1515 | **all 2020, no 1515 anywhere** |")
    w("| Y rails | on the 1515 slot centre | dropped 2.5 mm onto the 2020 slot centre; the XY joints take up the difference |")
    w("| Rear inner rails / Z posts | 1515 | 2020; rear rails 2.5 mm further back, Z posts 20 mm square |")
    w("| Gantry X beam | 1515 | 2020, same top face height, 5 mm deeper downward; X rail 2.5 mm further forward |")
    w("| Bed, Z rails, nozzle | | whole bed, Z carriages and nozzle 5 mm forward (X rail 2.5 mm forward); the gantry's Y travel stops are unchanged, so the nozzle reaches the same bed positions as stock: **firmware unchanged** |")
    w("| Belt paths | x = +-113.9 | x = +-116.4 (moved 2.5 mm out with the posts); rear corners and A/B motors 5 mm further back |\n")
    # ---- panels
    w("## Panels (new sizes)\n")
    w("Thickness and material are as stock. Cut-outs move with the panel. Each panel is in `STEP_parts/` for a DXF export or laser file.\n")
    w("| Panel | Qty | New size (mm) | File |")
    w("|---|---:|---|---|")
    for r in rep:
        if r["panel"]:
            d = sorted(r["size_mm"], reverse=True)
            w(f"| {r['name']} | {r['qty']} | {d[0]:g} x {d[1]:g} x {d[2]:g} | `STEP_parts/{r['file']}.step` |")
    w("")
    # ---- hardware
    w("## Hardware changes\n")
    rep_m = collections.Counter()
    for v in meta.values():
        if "replaced" not in v:                            # moved only (e.g. idler clamp screw), same hardware
            continue
        k = v["replaced"].replace(" (1) (1)", "").replace(" (1)", "").replace(" (2)", "")
        rep_m[k] += 1
    w("| Change | Qty | Where |")
    w("|---|---:|---|")
    where = {"M3x8 BHCS -> M5x10 BHCS": "frame blind joints: side rails and front rail into the posts",
             "M3x10 BHCS -> M5x10 BHCS": "tophat top-ring blind joints",
             "M3x40 BHCS -> M5x45 BHCS": "feet into the post bottoms (the model has both rear-right foot variants; you need 4)",
             "M3x8 BHCS -> M5x10 BHCS (tophat cam pin)": "pins in the front tophat post bottoms, caught by the idler cam locks",
             "M3x8 BHCS -> M3x10 BHCS + M3 washer 7 mm OD (1515 rear rail into 2020 slot)": "the kept 1515 rear rails into the 2020 side-rail slots; the washer stops the head pulling through the 6.2 mm slot"}
    for k, v in sorted(rep_m.items()):
        q = 4 if k.startswith("M3x40") else v
        w(f"| {k} | {q} | {where.get(k, '')} |")
    w("| + M3 hex nut | 4 | captive nuts for the shortened corner axles (nut trap in the drive/idler lower blocks) |")
    # count slot nuts
    fr = [wp.val().wrapped for nm, Ln, wp in F.frame_members() + F.tophat_members() + F.gantry_members() + F.bed_members()]
    fbb = [bbox(f) for f in fr]
    nslot = 0
    for r in I:
        leaf = r["path"].split("/")[-1]
        if not ("M3 Hexnut" in leaf or "M3 Hex Nut" in leaf or "Makerbeam" in leaf):
            continue
        if plan[r["i"]]["kind"] in ("drop",):
            continue
        b = bbox(load(os.path.join(OUT, f"{r['i']:04d}.brep")))
        c = (b[:3] + b[3:]) / 2
        if any(all(fb[k] - 0.5 < c[k] < fb[k + 3] + 0.5 for k in range(3)) for fb in fbb):
            nslot += 1
    w(f"| M3 hex nuts in extrusion slots -> M3 T-nuts for 2020 (roll-in or drop-in) | {nslot} | every printed part that bolts to a 2020 slot (drives, idlers, clips, skirts, feet, rail stops, spool holder...) |")
    w("| M2 hex adapter strips (Y rails) -> new printed 2020 M2 nut strips | 2 | `M2_Nut_Strip_2020`; same M2x6 screws and M2 nuts |")
    w(f"| GT2 6 mm belts A and B | {BELT_NEW:.0f} mm each (stock-routing equivalent {BELT_OLD:.0f} mm: +{BELT_NEW-BELT_OLD:.0f} mm) | measured on the belt pitch line of the generated loop |")
    w("")
    w("Screw lengths into 2020 slots: the printed parts keep their stock thickness, so stock M3 lengths still reach a 2020 T-nut. "
      "Check thread engagement when you assemble, and go 2 mm longer if a particular T-nut sits low.\n")
    # ---- printed parts
    w("## Printed parts\n")
    w("Every part below was regenerated for 2020. All other printed parts are the stock V0.2 R1 STLs "
      "(they only moved): see the list after the table.\n")
    w("| Part | Qty | Bounding box (mm, as installed) | Notes |")
    w("|---|---:|---|---|")
    notes = {
        "Drive Frame Lower": "outer walls +5 mm, bearing column +2.5 mm in X, rear wall to the new rear plane; hex nut trap for the corner axle",
        "Drive Frame Upper": "tower 20 x 20 over the post, upper-rail bolt now M5 with a 10 mm counterbore",
        "Idler Lower": "20 x 20 footprint, nut trap for the corner axle; rail clamp screw hole 1 mm further forward (y -94.3); rear relief pocket for the deeper XY joint at Y min (0.5 mm clearance)",
        "Idler Upper": "20 x 20 tower; d16.3 cam pocket, M5 rail bolt hole, d10.2 tophat pin entry; rail clamp screw + counterbore 1 mm further forward (about 2.2 mm wall to the relief); rear relief pocket for the XY joint at Y min",
        "Thumb Nut": "grip lobes trimmed to 15 mm diameter so the front knob clears the 2020 front rail at Z max",
        "Cam Lock": "new part: d16 rotary cam for the M5 tophat pin (6 mm hex key)",
        "XY Joint": "bearing stacks +2.5 mm outward and 5 mm forward (they follow the toolhead belt clamps), seat for the 20 mm deep beam, carriage mount 2.5 mm lower for the lowered Y rail",
        "Nut Strip": "new part, replaces the 1515 M2 hex adapter under each Y rail",
        "Foot Accent": "accent plate under the foot, grown to the 20 mm post (B = alternate rear-right accent)",
        "Foot": "wraps the 20 mm post corner; M5 post bolt with a 10 mm counterbore",
        "Side Skirts": "follows the 240 mm footprint; printed as front and rear halves (as stock: a whole side is too long for the V0 bed), one STL per half",
        "Skirt": "follows the 240 mm footprint",
        "Clip": "re-centred on the 2020 slot",
        "Hinge": "re-centred on the 2020 slot",
        "Spool Holder": "20 mm wide rear-rail mount",
        "Rail Stop": "Y rail end stops, 20 mm tall to match the 2020 rail",
        "Display": "follows the deeper front skirt",
        "Logo Insert": "skirt logo insert, 2.5 mm deeper to match the skirt pocket",
        "Door": "door hardware follows the new door panel size",
        "Rear Bed Mount": "re-fit to the 2020 bed frame and Z carriages (left: underside notched to clear the Z endstop mount at Z max)",
        "Stealth Bed Front": "20 mm arm pockets, M5 counterbores into the arm ends; lower front lip trimmed to clear the front rail at Z max",
        "T8 Nut Block": "follows the bed (leadscrew stays put)",
        "Z Endstop Mount": "20 mm Z post clamp",
        "Z Motor Mount": "re-fit between the 2020 Z posts and the rear rail",
        "Mid Panel": "fits between the 2020 Z posts",
        "Deck Panel": "notched around the 2020 Z posts and rear rail",
        "X Carriage Body": "2.5 mm deeper rear, so the nozzle stays at the stock offset from the shifted X rail",
        "Strain Relief": "follows the deeper carriage",
        "Fan Mount": "clears the 2020 rear rail",
        "Deck Panel Slot Insert": "new part: holds the 3 mm deck panel edge centred in the 6 mm slot (2 per side rail, 2 on the front rail)",
    }
    for r in rep:
        if r["panel"]:
            continue
        n = next((v for k, v in notes.items() if k in r["name"]), "re-fit to the 2020 frame")
        files = " + ".join(f"`{f}.stl`" for f in r["file"].split(" + "))
        w(f"| {files} | {r['qty']} | {r['size_mm'][0]} x {r['size_mm'][1]} x {r['size_mm'][2]} | {n} |")
    w("")
    w("Printed parts that only move (their stock STL still fits): " + ", ".join(sorted(unchanged)) + ".\n")
    w("""
## Build notes

* **Access holes for blind joints.** As on the stock V0, the rails join the posts with blind joints: the screw goes into the tapped rail end and its head sits in the post slot. Drill a 5 mm access hole through the post for the 3 mm hex key, on the face opposite each joining rail, 10 mm from the post end (that is the rail centreline, at both the bottom and the top). The 2020 rear inner rails join the side rails 47 mm from the rear end of each side rail (rail centreline y = 73), and the Z posts take M5 blind joints from the rear rails: drill those access holes 5 mm too.
* **Tapping.** Every 2020 end that takes a screw is tapped M5 into the 4.2 mm bore. That covers 4 post bottoms (feet), all 7 frame rails, the 2 upper side rails, the 4 tophat ring rails, and the bottoms of the 2 front tophat posts (cam pins).
* **T-nuts.** Everywhere the stock printer drops an M3 hex nut into a 1515 slot, use an M3 2020 T-nut (roll-in or hammer-head, 6 mm slot). The printed parts keep their stock wall thickness, so stock screw lengths work; check engagement as you go.
* **Bed frame.** The two 95 mm arms take an M5x10 blind joint into the 100 mm rear member (head in the rear member's front slot) and an M5x12 through the printed bed front into the arm's front end tap.
* **Firmware.** No change from the stock V0.2 config. The nozzle and the bed both moved 5 mm forward and the gantry's travel stops did not move, so at both Y limits the nozzle sits exactly where it does on stock relative to the bed (checked in the model: 3.43 mm and 123.43 mm from the plate's front edge, stock and 2020). Keep your stock `[stepper_x]`, `[stepper_y]` and `[stepper_z]` values.
* **Order of assembly** is unchanged from the stock manual. The drive and idler corner axles (M3x30) now go in from the top and catch a nut in the lower block before the block goes onto the post.
* **Tophat.** Thread the M5x10 pins into the front tophat post bottoms and leave 6.4 mm (head included) standing proud of the post end. The idler cam locks (6 mm hex key) close over the pin heads.
* **Deck panel.** The stock 3 mm deck panel now sits in a 6.2 mm slot. Slide two `Deck_Panel_Slot_Insert_2020` U-channels onto the panel edge per rail, or shim with tape.
""")
    open(os.path.join(outdir, "docs", "BOM_and_cut_list.md"), "w").write("\n".join(L) + "\n")
    print("wrote BOM")


if __name__ == "__main__":
    main(sys.argv[1])
