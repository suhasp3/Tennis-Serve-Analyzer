import cv2
import mediapipe as mp
import csv

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(static_image_mode=False,
                    model_complexity=2,
                    enable_segmentation=False,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5)

mp_drawing = mp.solutions.drawing_utils

video_path = "serve.mp4"
cap = cv2.VideoCapture(video_path)

# Prepare CSV file
csv_file = open("serve_landmarks.csv", mode="w", newline="")
csv_writer = csv.writer(csv_file)

# Write CSV header
landmark_names = [lm.name for lm in mp_pose.PoseLandmark]
header = []
for name in landmark_names:
    header.extend([f"{name}_x", f"{name}_y", f"{name}_z", f"{name}_visibility"])
csv_writer.writerow(header)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(rgb_frame)

    if results.pose_landmarks:
        # Draw landmarks
        mp_drawing.draw_landmarks(
            frame,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS
        )

        # Collect frame data
        row = []
        for lm in results.pose_landmarks.landmark:
            row.extend([lm.x, lm.y, lm.z, lm.visibility])
        csv_writer.writerow(row)

    cv2.imshow("Tennis Serve Pose Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
csv_file.close()
cv2.destroyAllWindows()
