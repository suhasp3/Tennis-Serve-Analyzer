import cv2, csv, math, numpy as np
import mediapipe as mp
import matplotlib.pyplot as plt

times, knees, elbows, seps, wrist_y = [], [], [], [], []

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

# ---------- helpers ----------
def angle_3pt(a, b, c):
    # a,b,c are (x,y,z). Angle at b in degrees.
    ax,ay,az = a; bx,by,bz = b; cx,cy,cz = c
    v1 = np.array([ax-bx, ay-by, az-bz])
    v2 = np.array([cx-bx, cy-by, cz-bz])
    n1 = np.linalg.norm(v1); n2 = np.linalg.norm(v2)
    if n1 == 0 or n2 == 0: return float("nan")
    cosang = np.dot(v1, v2) / (n1*n2)
    cosang = np.clip(cosang, -1.0, 1.0)
    return float(np.degrees(np.arccos(cosang)))

# Exponential moving average for a scalar
def ema(prev, x, alpha=0.2):
    if np.isnan(x): return prev
    if prev is None or np.isnan(prev): return x
    return alpha*x + (1-alpha)*prev

# ---------- setup ----------
video_path = "serve.mp4"
cap = cv2.VideoCapture(video_path)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

# CSVs: raw world landmarks + derived angles
lm_names = [lm.name for lm in mp_pose.PoseLandmark]
with open("serve_world_landmarks.csv", "w", newline="") as f_lm, \
     open("serve_angles.csv", "w", newline="") as f_ang, \
     mp_pose.Pose(static_image_mode=False,
                  model_complexity=2,
                  enable_segmentation=False,
                  min_detection_confidence=0.5,
                  min_tracking_confidence=0.5) as pose:
    lm_writer = csv.writer(f_lm)
    ang_writer = csv.writer(f_ang)

    # headers
    lm_header = ["frame","time_s"]
    for n in lm_names:
        lm_header += [f"{n}_Xw", f"{n}_Yw", f"{n}_Zw", f"{n}_vis"]
    lm_writer.writerow(lm_header)

    ang_header = ["frame","time_s","right_knee_deg","right_elbow_deg","hip_shoulder_sep_deg"]
    ang_writer.writerow(ang_header)

    # EMA state
    ema_knee = ema_elbow = ema_sep = None

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret: break
        time_s = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)

        # draw (optional)
        if res.pose_landmarks:
            mp_drawing.draw_landmarks(frame, res.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        # ---------- write world landmarks ----------
        row = [frame_idx, time_s]
        if res.pose_world_landmarks:
            lms = res.pose_world_landmarks.landmark
            for lm in lms:
                row += [lm.x, lm.y, lm.z, lm.visibility]
        else:
            # pad with NaNs if missing
            for _ in lm_names:
                row += [float("nan")]*4
        lm_writer.writerow(row)

        # ---------- quick angles ----------
        # indices
        R_HIP = mp_pose.PoseLandmark.RIGHT_HIP.value
        R_KNEE = mp_pose.PoseLandmark.RIGHT_KNEE.value
        R_ANKLE = mp_pose.PoseLandmark.RIGHT_ANKLE.value
        R_SHOULDER = mp_pose.PoseLandmark.RIGHT_SHOULDER.value
        R_ELBOW = mp_pose.PoseLandmark.RIGHT_ELBOW.value
        R_WRIST = mp_pose.PoseLandmark.RIGHT_WRIST.value
        L_SHOULDER = mp_pose.PoseLandmark.LEFT_SHOULDER.value
        L_HIP = mp_pose.PoseLandmark.LEFT_HIP.value

        rknee = relbow = sep = float("nan")
        if res.pose_world_landmarks:
            P = res.pose_world_landmarks.landmark
            # Knee flexion (hip-knee-ankle)
            rknee = angle_3pt(
                (P[R_HIP].x, P[R_HIP].y, P[R_HIP].z),
                (P[R_KNEE].x, P[R_KNEE].y, P[R_KNEE].z),
                (P[R_ANKLE].x, P[R_ANKLE].y, P[R_ANKLE].z)
            )
            # Elbow extension (shoulder-elbow-wrist)
            relbow = angle_3pt(
                (P[R_SHOULDER].x, P[R_SHOULDER].y, P[R_SHOULDER].z),
                (P[R_ELBOW].x, P[R_ELBOW].y, P[R_ELBOW].z),
                (P[R_WRIST].x, P[R_WRIST].y, P[R_WRIST].z)
            )
            # Hip–shoulder separation (2D proxy in horizontal plane)
            shoulder_vec = np.array([P[R_SHOULDER].x - P[L_SHOULDER].x,
                                     0.0,
                                     P[R_SHOULDER].z - P[L_SHOULDER].z])
            hip_vec = np.array([P[R_HIP].x - P[L_HIP].x, 0.0,
                                P[R_HIP].z - P[L_HIP].z])
            def angle_between(u,v):
                nu, nv = np.linalg.norm(u), np.linalg.norm(v)
                if nu==0 or nv==0: return float("nan")
                c = np.dot(u,v)/(nu*nv)
                return float(np.degrees(np.arccos(np.clip(c,-1,1))))
            sep = angle_between(shoulder_vec, hip_vec)

        # Smooth a bit to kill jitter
        ema_knee  = ema(ema_knee, rknee,  alpha=0.25)
        ema_elbow = ema(ema_elbow, relbow, alpha=0.25)
        ema_sep   = ema(ema_sep, sep,     alpha=0.25)

        ang_writer.writerow([frame_idx, time_s, ema_knee, ema_elbow, ema_sep])
       
        # collect series for simple event detection and plotting
        times.append(time_s)
        knees.append(ema_knee)
        elbows.append(ema_elbow)
        seps.append(ema_sep)

        # track wrist height from world landmarks (for contact proxy)
        if res.pose_world_landmarks:
            P = res.pose_world_landmarks.landmark
            wrist_y.append(P[R_WRIST].y)  # in MediaPipe world coords, more negative ≈ higher
        else:
            wrist_y.append(float("nan"))

        cv2.imshow("Pose", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
        frame_idx += 1
T = np.array(times); K = np.array(knees); WY = np.array(wrist_y)

# 1) deepest knee bend (minimum knee angle)
knee_min_idx = int(np.nanargmin(K))
t_knee_min = T[knee_min_idx]
knee_min_deg = K[knee_min_idx]

# 2) contact proxy = highest wrist (smallest Y) AFTER the knee bend
post = slice(knee_min_idx, None)
contact_idx = knee_min_idx + int(np.nanargmin(WY[post]))
t_contact = T[contact_idx]

# 3) duration from knee drive to contact
drive_ms = (t_contact - t_knee_min) * 1000.0

print(f"Deepest knee bend: {knee_min_deg:.1f}° @ {t_knee_min:.3f}s")
print(f"Contact (proxy via wrist height): {t_contact:.3f}s")
print(f"Drive→contact duration: {drive_ms:.0f} ms")

# quick plot of knee angle with markers
plt.figure(figsize=(10,4))
plt.plot(T, K, label="Right knee angle (°)")
plt.axvline(t_knee_min, linestyle="--", label="Knee bend")
plt.axvline(t_contact, linestyle="--", label="Contact (proxy)")
plt.xlabel("Time (s)"); plt.ylabel("Angle (°)"); plt.legend(); plt.tight_layout()
plt.show()

cap.release()
cv2.destroyAllWindows()
