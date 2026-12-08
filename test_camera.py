
import cv2

print("Searching for available cameras...")

for index in range(5):

    cap = cv2.VideoCapture(
        index,
        cv2.CAP_MSMF
    )

    if not cap.isOpened():
        print(f"Camera {index}: Not available")
        cap.release()
        continue

    print(f"Testing Camera {index}")

    for _ in range(15):
        success, frame = cap.read()

    if success and frame is not None:

        print(
            f"Camera {index}: Frame received"
        )

        cv2.imshow(
            f"Camera {index} - Press any key",
            frame
        )

        cv2.waitKey(0)
        cv2.destroyAllWindows()

    else:
        print(f"Camera {index}: No video")

    cap.release()

print("Camera testing completed.")
