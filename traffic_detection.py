from ultralytics import YOLO
import cv2
import matplotlib.pyplot as plt
from collections import deque

# Load YOLO model
model = YOLO("yolov8s.pt")

cap = cv2.VideoCapture("traffic.mp4")

cv2.namedWindow("Traffic Monitoring", cv2.WINDOW_NORMAL)

traffic_history = deque(maxlen=20)
traffic_graph = deque(maxlen=50)

plt.ion()
fig, ax = plt.subplots()

emergency_mode = False


# -----------------------------
# TRAFFIC LIGHT FUNCTION
# -----------------------------
def draw_traffic_light(frame, signal):

    off = (60,60,60)

    red = off
    yellow = off
    green = off

    if signal == "RED":
        red = (0,0,255)

    elif signal == "YELLOW":
        yellow = (0,255,255)

    elif signal == "GREEN":
        green = (0,255,0)

    cv2.circle(frame,(1150,100),20,red,-1)
    cv2.circle(frame,(1150,150),20,yellow,-1)
    cv2.circle(frame,(1150,200),20,green,-1)


while True:

    ret, frame = cap.read()

    if not ret:
        break

    # -----------------------------
    # CROP SKY AREA (focus on road)
    # -----------------------------
    frame = frame[int(frame.shape[0]*0.35): , :]

    # resize for processing
    frame = cv2.resize(frame,(1280,720))

    height, width = frame.shape[:2]

    # -----------------------------
    # VEHICLE DETECTION
    # -----------------------------
    results = model(frame, imgsz=1280, conf=0.2, verbose=False)

    zone1 = int(height * 0.55)
    zone2 = int(height * 0.75)

    zone_A = 0
    zone_B = 0
    zone_C = 0

    annotated_frame = results[0].plot(conf=False)

    for box in results[0].boxes:

        cls = int(box.cls.item())

        if cls in [2,3,5,7]:

            x1,y1,x2,y2 = box.xyxy[0]

            x1 = int(x1.item())
            y1 = int(y1.item())
            x2 = int(x2.item())
            y2 = int(y2.item())

            width_box = x2 - x1
            height_box = y2 - y1

            # -----------------------------
            # IGNORE VERY SMALL DETECTIONS
            # -----------------------------
            if width_box < 20 or height_box < 20:
                continue

            center_y = int((y1 + y2) / 2)

            if center_y < zone1:
                zone_A += 1

            elif center_y < zone2:
                zone_B += 1

            else:
                zone_C += 1

    total = zone_A + zone_B + zone_C

    traffic_history.append(total)
    traffic_graph.append(total)

    # -----------------------------
    # TRAFFIC DENSITY
    # -----------------------------
    if total < 10:
        density = "LOW"
        signal = "GREEN"

    elif total < 25:
        density = "MEDIUM"
        signal = "YELLOW"

    else:
        density = "HIGH"
        signal = "RED"

    # -----------------------------
    # TRAFFIC TREND
    # -----------------------------
    prediction = "STABLE"

    if len(traffic_history) >= 5:

        if traffic_history[-1] > traffic_history[0] + 5:
            prediction = "INCREASING"

        elif traffic_history[-1] < traffic_history[0] - 5:
            prediction = "DECREASING"

    if emergency_mode:
        signal = "GREEN"

    # -----------------------------
    # DRAW ZONES
    # -----------------------------
    cv2.line(annotated_frame,(0,zone1),(width,zone1),(255,0,0),2)
    cv2.line(annotated_frame,(0,zone2),(width,zone2),(255,0,0),2)

    draw_traffic_light(annotated_frame, signal)

    # -----------------------------
    # DISPLAY TEXT
    # -----------------------------
    cv2.putText(annotated_frame,f"Zone A: {zone_A}",(20,40),
                cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,255,0),2)

    cv2.putText(annotated_frame,f"Zone B: {zone_B}",(20,80),
                cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,255,0),2)

    cv2.putText(annotated_frame,f"Zone C: {zone_C}",(20,120),
                cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,255,0),2)

    cv2.putText(annotated_frame,f"Total Vehicles: {total}",(20,160),
                cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,255,255),2)

    cv2.putText(annotated_frame,f"Density: {density}",(20,200),
                cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,0),2)

    cv2.putText(annotated_frame,f"Prediction: {prediction}",(20,240),
                cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,0,255),2)

    if emergency_mode:
        cv2.putText(annotated_frame,"EMERGENCY MODE",
                    (400,350),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.3,(0,0,255),3)

    cv2.imshow("Traffic Monitoring", annotated_frame)

    # -----------------------------
    # TRAFFIC GRAPH
    # -----------------------------
    ax.clear()
    ax.plot(list(traffic_graph))
    ax.set_title("Traffic Density Over Time")
    ax.set_xlabel("Frame")
    ax.set_ylabel("Vehicle Count")
    plt.pause(0.001)

    key = cv2.waitKey(1)

    if key == 27:
        break

    if key == ord("e"):
        emergency_mode = True

    if key == ord("r"):
        emergency_mode = False


cap.release()
cv2.destroyAllWindows()