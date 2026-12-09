"""Detect ArUco markers and connecting lines, trace path, and stream to Arduino Uno."""
import argparse
import heapq
import math
import os
import time
import cv2
import numpy as np

# ---------------- Default Configuration ----------------
DEFAULT_IMAGE      = os.path.join("assets", "input_pattern.png")
DEFAULT_OUT_IMAGE  = os.path.join("assets", "solved_overlay.png")
SCALE_CM_PER_PIXEL = 0.1      # Real-world cm per image pixel
DEFAULT_PORT       = "COM7"   # Update to match your Arduino Uno COM port
DEFAULT_BAUD       = 9600


def detect_aruco_markers(gray):
    """Detect ArUco markers using OpenCV's ArucoDetector API."""
    dict_ids = [
        cv2.aruco.DICT_4X4_50,
        cv2.aruco.DICT_4X4_250,
        cv2.aruco.DICT_5X5_100,
        cv2.aruco.DICT_6X6_100,
        cv2.aruco.DICT_ARUCO_ORIGINAL,
    ]

    best_corners, best_ids = None, None
    for d_id in dict_ids:
        if hasattr(cv2.aruco, "getPredefinedDictionary"):
            aruco_dict = cv2.aruco.getPredefinedDictionary(d_id)
            params = cv2.aruco.DetectorParameters()
            detector = cv2.aruco.ArucoDetector(aruco_dict, params)
            corners, ids, _ = detector.detectMarkers(gray)
        else:
            aruco_dict = cv2.aruco.Dictionary_get(d_id)
            params = cv2.aruco.DetectorParameters_create()
            corners, ids, _ = cv2.aruco.detectMarkers(gray, aruco_dict, parameters=params)

        if ids is not None and len(ids) > (0 if best_ids is None else len(best_ids)):
            best_corners, best_ids = corners, ids
            if len(ids) >= 2:
                break

    if best_ids is None or len(best_ids) < 2:
        raise RuntimeError("Fewer than 2 ArUco markers detected. Check lighting, focus, or dictionary.")

    markers = []
    for corner, marker_id in zip(best_corners, best_ids.flatten()):
        pts = corner[0]
        cx = float(np.mean(pts[:, 0]))
        cy = float(np.mean(pts[:, 1]))
        markers.append({
            "id": int(marker_id),
            "center": (cx, cy),
            "corners": pts.astype(np.int32),
        })
    return markers


def build_connector_mask(gray, markers):
    """Isolate connecting line segments by masking out the detected ArUco squares."""
    _, mask = cv2.threshold(gray, 110, 255, cv2.THRESH_BINARY_INV)

    erase_mask = np.zeros_like(mask)
    for m in markers:
        cv2.fillPoly(erase_mask, [m["corners"]], 255)
    erase_mask = cv2.dilate(erase_mask, np.ones((7, 7), np.uint8))

    connectors = cv2.bitwise_and(mask, cv2.bitwise_not(erase_mask))
    return cv2.dilate(connectors, np.ones((5, 5), np.uint8))


def has_connecting_line(conn_mask, p, q, samples=25):
    """Verify whether a black connector segment links two marker centers."""
    hits = 0
    for t in np.linspace(0.25, 0.75, samples):
        x = int(round(p[0] + t * (q[0] - p[0])))
        y = int(round(p[1] + t * (q[1] - p[1])))
        if 0 <= y < conn_mask.shape[0] and 0 <= x < conn_mask.shape[1]:
            if conn_mask[y, x] > 0:
                hits += 1
    return (hits / samples) >= 0.25


def order_markers(markers, conn_mask, start_id=None, end_id=None, reverse_auto=False):
    """Build orthogonal graph of connected markers and solve shortest path."""
    pts = [m["center"] for m in markers]
    ids = [m["id"] for m in markers]

    side_lengths = [
        math.hypot(m["corners"][1][0] - m["corners"][0][0],
                   m["corners"][1][1] - m["corners"][0][1])
        for m in markers
    ]
    tol = max(12.0, 0.35 * float(np.median(side_lengths)))

    graph = {i: [] for i in range(len(markers))}
    for i, p in enumerate(pts):
        nearest = {}
        for j, q in enumerate(pts):
            if i == j:
                continue
            dx, dy = q[0] - p[0], q[1] - p[1]
            if abs(dx) < tol:
                direction = "D" if dy > 0 else "U"
            elif abs(dy) < tol:
                direction = "R" if dx > 0 else "L"
            else:
                continue

            dist = math.hypot(dx, dy)
            if direction not in nearest or dist < nearest[direction][0]:
                nearest[direction] = (dist, j)

        for dist, j in nearest.values():
            if has_connecting_line(conn_mask, p, pts[j]):
                graph[i].append((dist, j))

    if start_id is not None and end_id is not None:
        if start_id not in ids or end_id not in ids:
            raise RuntimeError(f"Configured start_id={start_id} or end_id={end_id} not found in {ids}")
        start_idx, end_idx = ids.index(start_id), ids.index(end_id)
    else:
        endpoints = [i for i, nbrs in graph.items() if len(nbrs) == 1]
        if len(endpoints) != 2:
            raise RuntimeError(
                f"Expected 2 path endpoints, found {len(endpoints)}. Pass --start-id and --end-id explicitly."
            )
        endpoints.sort(key=lambda idx: ids[idx], reverse=reverse_auto)
        start_idx, end_idx = endpoints[0], endpoints[1]

    pq = [(0.0, start_idx)]
    best = {start_idx: 0.0}
    parent = {start_idx: None}

    while pq:
        d, u = heapq.heappop(pq)
        if u == end_idx:
            break
        if d > best.get(u, float("inf")):
            continue
        for w, v in graph[u]:
            nd = d + w
            if nd < best.get(v, float("inf")):
                best[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd, v))

    if end_idx not in parent:
        raise RuntimeError("No connected path found between start and end ArUco markers.")

    order = []
    cur = end_idx
    while cur is not None:
        order.append(cur)
        cur = parent[cur]
    order.reverse()
    return [markers[i] for i in order]


def get_turns(ordered_markers):
    """Convert ordered marker coordinates into ['S', 'SF', 'R', 'L', 'SB', 'F'] commands."""
    pts = [m["center"] for m in ordered_markers]
    turns = ["S"]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        d1 = (b[0] - a[0], b[1] - a[1])
        d2 = (c[0] - b[0], c[1] - b[1])
        cross = d1[0] * d2[1] - d1[1] * d2[0]
        dot = d1[0] * d2[0] + d1[1] * d2[1]
        angle = math.degrees(math.atan2(cross, dot))

        if -45 <= angle <= 45:
            turns.append("SF")
        elif 45 < angle < 135:
            turns.append("R")
        elif -135 < angle < -45:
            turns.append("L")
        else:
            turns.append("SB")
    turns.append("F")
    return turns


def count_segment_pixels(img_shape, p, q):
    seg_mask = np.zeros(img_shape[:2], dtype=np.uint8)
    pt1 = (int(round(p[0])), int(round(p[1])))
    pt2 = (int(round(q[0])), int(round(q[1])))
    cv2.line(seg_mask, pt1, pt2, 255, thickness=1)
    return cv2.countNonZero(seg_mask)


def save_debug_image(img, ordered_markers, turns, out_path):
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    vis = img.copy()
    for idx, (m, cmd) in enumerate(zip(ordered_markers, turns)):
        cv2.polylines(vis, [m["corners"]], True, (0, 200, 0), 2)
        cx, cy = int(round(m["center"][0])), int(round(m["center"][1]))
        cv2.circle(vis, (cx, cy), 4, (0, 0, 255), -1)
        label = f"#{idx} ID:{m['id']} [{cmd}]"
        cv2.putText(vis, label, (cx - 35, cy - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 0), 1, cv2.LINE_AA)

        if idx + 1 < len(ordered_markers):
            nx = int(round(ordered_markers[idx + 1]["center"][0]))
            ny = int(round(ordered_markers[idx + 1]["center"][1]))
            cv2.line(vis, (cx, cy), (nx, ny), (0, 180, 255), 2)

    cv2.imwrite(out_path, vis)
    print(f"Saved visual check to: {out_path}")


def send_to_arduino(turns, step_distances, port, baud):
    import serial
    payload = ",".join(f"{cmd}:{dist:.1f}" for cmd, dist in zip(turns, step_distances)) + "\n"
    print(f"Connecting to Arduino on {port} at {baud} baud...")
    with serial.Serial(port, baud, timeout=1) as ser:
        deadline = time.time() + 5.0
        while time.time() < deadline:
            if ser.readline().decode(errors="ignore").strip() == "READY":
                break
        else:
            time.sleep(2.0)

        print(f"Sending: {payload.strip()}")
        ser.write(payload.encode("utf-8"))
        ser.flush()
        time.sleep(0.3)
        print("Payload sent. Disconnect USB and place robot on start mark.")


def main():
    parser = argparse.ArgumentParser(description="Decode ArUco path image and optionally stream to Arduino.")
    parser.add_argument("image", nargs="?", default=DEFAULT_IMAGE, help="Path to input ArUco image")
    parser.add_argument("--out", default=DEFAULT_OUT_IMAGE, help="Path to save annotated output image")
    parser.add_argument("--scale", type=float, default=SCALE_CM_PER_PIXEL, help="Centimeters per pixel")
    parser.add_argument("--start-id", type=int, default=None, help="Explicit start ArUco marker ID")
    parser.add_argument("--end-id", type=int, default=None, help="Explicit end ArUco marker ID")
    parser.add_argument("--reverse", action="store_true", help="Reverse auto-detected endpoint order")
    parser.add_argument("--serial", action="store_true", help="Stream decoded path to Arduino over UART")
    parser.add_argument("--port", default=DEFAULT_PORT, help="Arduino serial port (e.g., COM7)")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD, help="Serial baud rate")
    args = parser.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        raise FileNotFoundError(f"Image not found: {args.image}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    markers = detect_aruco_markers(gray)
    conn_mask = build_connector_mask(gray, markers)
    ordered = order_markers(markers, conn_mask, args.start_id, args.end_id, args.reverse)

    turns = get_turns(ordered)
    pts = [m["center"] for m in ordered]
    seg_pixels = [count_segment_pixels(img.shape, a, b) for a, b in zip(pts, pts[1:])]
    seg_cm = [round(px * args.scale, 1) for px in seg_pixels]
    step_distances = seg_cm + [0.0]

    ordered_ids = [m["id"] for m in ordered]
    cpp_items = ", ".join(f'"{t}"' for t in turns)

    print(f"Detected ArUco IDs (path order): {ordered_ids}")
    print(f"Python Array   : {turns}")
    print(f"Arduino C++    : const char* PATH[] = {{{cpp_items}}};")
    print(f"Segment Pixels : {seg_pixels} px")
    print(f"Segment Lengths: {seg_cm} cm (Scale: {args.scale} cm/px)")

    save_debug_image(img, ordered, turns, args.out)

    if args.serial:
        send_to_arduino(turns, step_distances, args.port, args.baud)


if __name__ == "__main__":
    main()
