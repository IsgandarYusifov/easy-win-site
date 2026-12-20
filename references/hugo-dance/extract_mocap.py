import json
import math
import os
import sys
import cv2
import numpy as np
import mediapipe as mp

BASE_DIR = r"C:\Users\aurabook\OneDrive\Desktop\EASY WIn\references\hugo-dance"
VID_PATH = os.path.join(BASE_DIR, "hugo_ref.mp4")
MODEL_PATH = os.path.join(BASE_DIR, "pose_landmarker_lite.task")
OUT_JSON = os.path.join(BASE_DIR, "hugo_mocap.json")

# MediaPipe Pose landmark indices
L_SH, R_SH = 11, 12
L_EL, R_EL = 13, 14
L_WR, R_WR = 15, 16
L_HI, R_HI = 23, 24
L_KN, R_KN = 25, 26
L_AN, R_AN = 27, 28


def norm(v):
    n = np.linalg.norm(v)
    if n < 1e-6:
        return np.array([0.0, -1.0, 0.0], dtype=float)
    return v / n


def vec_to_three(p):
    # Image coords: x right (+X), y down (-Y), z away from camera (-Z)
    # Three.js coords (character faces +Z toward camera): x right (+X), y up (+Y), z toward camera (+Z)
    return np.array([float(p[0]), float(-p[1]), float(-p[2])], dtype=float)


def extract_frames():
    cap = cv2.VideoCapture(VID_PATH)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open {VID_PATH}")
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(src_fps / 15.0)))  # ~15 fps crisp mocap
    out_fps = src_fps / step

    raw = []
    # Use Tasks API (MediaPipe 0.10+/1.x)
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    base_opts = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    opts = vision.PoseLandmarkerOptions(
        base_options=base_opts,
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.45,
        min_tracking_confidence=0.45,
    )

    frame_idx = 0
    saved = 0
    with vision.PoseLandmarker.create_from_options(opts) as landmarker:
        while True:
            ok, bgr = cap.read()
            if not ok:
                break
            if frame_idx % step == 0:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                ts_ms = int((frame_idx / src_fps) * 1000)
                res = landmarker.detect_for_video(mp_img, ts_ms)
                if res.pose_landmarks and len(res.pose_landmarks) > 0:
                    lm2d = res.pose_landmarks[0]
                    lm3d = res.pose_world_landmarks[0] if res.pose_world_landmarks else lm2d

                    def p3(idx):
                        p = lm3d[idx]
                        return vec_to_three([p.x, p.y, p.z])

                    def p2(idx):
                        p = lm2d[idx]
                        return np.array([p.x, p.y], dtype=float)

                    sh_mid = 0.5 * (p3(L_SH) + p3(R_SH))
                    hi_mid = 0.5 * (p3(L_HI) + p3(R_HI))
                    torso_vec = norm(sh_mid - hi_mid)
                    hip_mid_2d = 0.5 * (p2(L_HI) + p2(R_HI))
                    an_mid_2d = 0.5 * (p2(L_AN) + p2(R_AN))
                    # Approximate body height in 2D image coords for normalized bounce/sway
                    sh_mid_2d = 0.5 * (p2(L_SH) + p2(R_SH))
                    torso_h = max(0.05, abs(hip_mid_2d[1] - sh_mid_2d[1]))

                    # Note: mirror Left/Right relative to viewer (screen-left = character right if facing camera)
                    # MediaPipe L_SH is subject's anatomical LEFT (which appears on viewer's RIGHT when facing camera!)
                    # Our Three.js Sahur faces +Z toward viewer: Sahur's LEFT side is +X (viewer's RIGHT)
                    # or keep side = -1 (screen-left) matching MP R_SH and side = +1 (screen-right) matching MP L_SH!
                    frame_data = {
                        "bx": float((hip_mid_2d[0] - 0.5) * 1.4),
                        "by": float((0.56 - hip_mid_2d[1]) * 1.8),
                        "tx": float(torso_vec[0]),
                        "ty": float(torso_vec[1]),
                        "tz": float(torso_vec[2] * 0.45),
                        # Screen-left (MP R_*)
                        "uL": norm(p3(R_EL) - p3(R_SH)).tolist(),
                        "fL": norm(p3(R_WR) - p3(R_EL)).tolist(),
                        "tL": norm(p3(R_KN) - p3(R_HI)).tolist(),
                        "sL": norm(p3(R_AN) - p3(R_KN)).tolist(),
                        # Screen-right (MP L_*)
                        "uR": norm(p3(L_EL) - p3(L_SH)).tolist(),
                        "fR": norm(p3(L_WR) - p3(L_EL)).tolist(),
                        "tR": norm(p3(L_KN) - p3(L_HI)).tolist(),
                        "sR": norm(p3(L_AN) - p3(L_KN)).tolist(),
                        "th": float(torso_h),
                    }
                    raw.append(frame_data)
                    saved += 1
            frame_idx += 1

    cap.release()
    print(f"EXTRACTED: {saved} frames from {frame_idx} total (fps={out_fps:.2f})", flush=True)
    if saved < 10:
        raise RuntimeError("Too few pose frames detected!")

    # Gentle 3-tap temporal smoothing to kill webcam/compression jitter while preserving crisp snaps!
    keys_vec = ["uL", "fL", "tL", "sL", "uR", "fR", "tR", "sR"]
    smooth = []
    # Normalize by median hip Y so character stays grounded cleanly
    med_by = float(np.median([r["by"] for r in raw]))
    med_bx = float(np.median([r["bx"] for r in raw]))

    for i in range(len(raw)):
        i0 = max(0, i - 1)
        i2 = min(len(raw) - 1, i + 1)
        out = {}
        out["bx"] = round(float((raw[i0]["bx"] + 2 * raw[i]["bx"] + raw[i2]["bx"]) * 0.25 - med_bx), 3)
        out["by"] = round(float((raw[i0]["by"] + 2 * raw[i]["by"] + raw[i2]["by"]) * 0.25 - med_by), 3)
        tv = norm(np.array([
            raw[i0]["tx"] + 2 * raw[i]["tx"] + raw[i2]["tx"],
            raw[i0]["ty"] + 2 * raw[i]["ty"] + raw[i2]["ty"],
            raw[i0]["tz"] + 2 * raw[i]["tz"] + raw[i2]["tz"],
        ]))
        out["t"] = [round(float(x), 3) for x in tv]
        for k in keys_vec:
            vv = norm(
                np.array(raw[i0][k]) * 0.25 +
                np.array(raw[i][k]) * 0.50 +
                np.array(raw[i2][k]) * 0.25
            )
            # Soften wild Z depth noise from monocular pose estimation
            vv = norm(np.array([vv[0], vv[1], vv[2] * 0.60]))
            out[k] = [round(float(x), 3) for x in vv]
        smooth.append(out)

    # Compact array format for ultra-fast inline JS embedding!
    # [bx, by, tx,ty,tz, uLx,uLy,uLz, fLx,fLy,fLz, tLx,tLy,tLz, sLx,sLy,sLz, uRx,uRy,uRz, fRx,fRy,fRz, tRx,tRy,tRz, sRx,sRy,sRz]
    compact = []
    for f in smooth:
        row = [f["bx"], f["by"], *f["t"], *f["uL"], *f["fL"], *f["tL"], *f["sL"], *f["uR"], *f["fR"], *f["tR"], *f["sR"]]
        compact.append(row)

    payload = {
        "fps": round(out_fps, 2),
        "count": len(compact),
        "frames": compact,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, separators=(",", ":"))
    print(f"SAVED: {OUT_JSON} ({os.path.getsize(OUT_JSON)} bytes, {len(compact)} frames)", flush=True)


if __name__ == "__main__":
    extract_frames()
