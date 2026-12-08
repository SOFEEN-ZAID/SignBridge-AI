
# 🤟 SignBridge AI Pro

### Intelligent Sign Language Recognition and Learning Platform

![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/Frontend-React-cyan)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green)
![TensorFlow](https://img.shields.io/badge/AI-TensorFlow-orange)
![OpenCV](https://img.shields.io/badge/Vision-OpenCV-red)
![Version](https://img.shields.io/badge/Version-1.0.0-purple)

## 📌 Project Overview

SignBridge AI Pro is an AI-powered accessibility
platform designed to recognize alphabet signs
using real-time camera input.

The platform combines Computer Vision, Machine
Learning and Deep Learning to support American
Sign Language (ASL) and Indian Sign Language (ISL).

It includes a desktop application and a modern
full-stack web application.

## 🚀 Key Features

- Real-time camera-based sign recognition
- American Sign Language support
- Indian Sign Language support
- CNN-based image classification
- Random Forest landmark recognition
- LSTM-based dynamic sign recognition
- Automatic hybrid recognition
- Sign-to-text conversion
- Text-to-speech communication
- Automatic sentence building
- Smart Learning Lab
- Personalized practice recommendations
- Rule-based Learning Assistant
- XP, levels and achievements
- Recognition history management
- SQLite database integration
- Interactive analytics dashboard
- JSON and CSV report export
- Dark and light themes
- One-click application launchers

## 🧠 Artificial Intelligence Models

### Convolutional Neural Network (CNN)

Recognizes static alphabet signs from
processed hand images.

### Random Forest

Classifies alphabet signs using normalized
hand landmark features extracted by MediaPipe.

### Long Short-Term Memory (LSTM)

Recognizes dynamic ASL signs such as J and Z
using sequences of hand landmarks.

### Hybrid Recognition Engine

Combines landmark recognition and movement
analysis to select static or dynamic recognition.

## 📊 Model Evaluation Results

| Model | Evaluation Accuracy |
|-------|---------------------|
| ASL CNN | 97.22% |
| ISL CNN | 100% |
| ASL Random Forest | 98.51% |
| ISL Random Forest | 99.84% |
| ASL Improved Random Forest | 98.56% |
| ASL LSTM | 100% |

The improved ASL Random Forest achieved 92.40%
accuracy on a separate custom camera test set.

These results are based on development evaluation
datasets. They do not guarantee equivalent
performance on unseen users or real-world cameras.

The dynamic ASL evaluation uses a small dataset.
Independent signer validation remains future work.

## 📂 Dataset

| Language | Processed Images | Static Classes |
|----------|------------------|----------------|
| ASL | 12,000 | 24 |
| ISL | 13,000 | 26 |
| Total | 25,000 | 50 |

Additional custom camera samples and dynamic
hand landmark sequences were collected to
improve recognition performance.

Datasets are excluded from this repository.
Original dataset licenses must be respected.

## 🛠️ Technology Stack

| Category | Technologies |
|----------|--------------|
| Programming | Python, JavaScript |
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI, Uvicorn |
| Computer Vision | OpenCV, MediaPipe |
| Machine Learning | Scikit-learn |
| Deep Learning | TensorFlow, Keras |
| AI Models | CNN, Random Forest, LSTM |
| Database | SQLite |
| Visualization | Recharts, Matplotlib |
| Desktop GUI | Tkinter |
| Speech | Windows SAPI, Web Speech API |
| Version Control | Git, GitHub |

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Camera Input] --> B[OpenCV and MediaPipe]
    B --> C[Hybrid Recognition Engine]
    C --> D[CNN]
    C --> E[Random Forest]
    C --> F[LSTM]
    D --> G[Sign Prediction]
    E --> G
    F --> G
    G --> H[Sentence Builder]
    H --> I[Text to Speech]
    H --> J[SQLite Database]
    K[React Frontend] <--> L[FastAPI Backend]
    L --> B
    L <--> J
    L --> M[Learning Engine]
    L --> N[Analytics Engine]
```

## 📁 Project Structure

```text
SignBridge-AI/
│
├── backend/
│   ├── main.py
│   ├── recognition_service.py
│   ├── history_api.py
│   ├── learning_api.py
│   └── analytics_api.py
│
├── core/
│   ├── hand_tracker.py
│   ├── landmark_extractor.py
│   ├── landmark_predictor.py
│   ├── dynamic_predictor.py
│   ├── hybrid_engine.py
│   ├── learning_engine.py
│   ├── learning_assistant.py
│   ├── sentence_builder.py
│   ├── speech_engine.py
│   ├── analytics_engine.py
│   └── database.py
│
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── Dashboard.jsx
│       │   ├── LiveRecognition.jsx
│       │   ├── LearningLab.jsx
│       │   ├── Analytics.jsx
│       │   ├── History.jsx
│       │   └── Settings.jsx
│       └── App.jsx
│
├── training/
├── assets/
├── launcher.py
├── config.py
├── live_recognition_pro.py
├── learning_dashboard.py
├── analytics_dashboard.py
├── assistant_dashboard.py
├── history_dashboard.py
├── StartSignBridge.bat
├── StartWebsite.bat
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation

### Prerequisites

- Windows
- Python 3.12
- Node.js and npm
- Git
- Webcam or compatible external camera

### 1. Clone Repository

```bash
git clone https://github.com/SOFEEN-ZAID/SignBridge-AI.git
cd SignBridge-AI
```

### 2. Create Virtual Environment

```cmd
python -m venv venv
venv\Scripts\activate.bat
```

### 3. Install Python Dependencies

```cmd
pip install -r requirements.txt
```

### 4. Install Frontend Dependencies

```cmd
cd frontend
npm install
cd ..
```

### 5. Prepare AI Models

Trained model files are not included in the
source-code repository.

Prepare the datasets and train the required
models using the scripts in the training folder,
or obtain compatible model files when available.

Place the trained models and their corresponding
label files inside the models directory.

Full recognition functionality requires these
model files.

## ▶️ Running the Application

### Desktop Application

Double-click:

```text
StartSignBridge.bat
```

Alternatively:

```cmd
python launcher.py
```

### Full-Stack Web Application

Double-click:

```text
StartWebsite.bat
```

Alternatively, start the backend:

```cmd
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open another terminal:

```cmd
cd frontend
npm run dev
```

### Local Application URLs

- Website: http://127.0.0.1:5173
- Backend: http://127.0.0.1:8000
- API Documentation: http://127.0.0.1:8000/docs

## 🌐 Website Modules

### Dashboard

Displays dataset statistics, model evaluation
results and backend service availability.

### Live Recognition

Provides real-time camera recognition,
sentence building and speech output.

### Learning Lab

Provides interactive challenges, automatic
evaluation, difficulty levels and recommendations.

### Analytics

Displays model performance, dataset distribution
and saved learning statistics.

### History

Allows users to search, speak, delete and
export saved sentences.

### Settings

Provides language preferences, appearance
settings and system information.

## 📸 Screenshots


## 📸 Application Screenshots

### Main Dashboard
![Dashboard](screenshots/dashboard.png)

### Live Recognition
![Recognition](screenshots/recognition.png)

### Smart Learning Lab
![Learning Lab](screenshots/learning.png)

### Advanced Analytics
![Analytics](screenshots/analytics.png)

### Recognition History
![History](screenshots/history.png)

### Application Settings
![Settings](screenshots/settings.png)

### Desktop Application
![Desktop](screenshots/desktop.png)


## 🔒 Privacy and Security

- Camera processing uses the local backend.
- History and learning progress use local SQLite.
- Personal datasets and databases are excluded
  from version control.
- Backend services are restricted to localhost.
- The current backend is designed for single-user
  local operation.

## ⚠️ Current Limitations

- Recognizes trained alphabet signs rather than
  unrestricted sign language conversations.
- ISL dynamic recognition is not implemented.
- Recognition depends on camera quality,
  lighting and hand positioning.
- Independent real-world validation is needed.
- Full public backend deployment is pending.

## 🔮 Future Enhancements

- Continuous sign language recognition
- Word and sentence-level translation
- ISL dynamic gesture recognition
- Independent multi-user evaluation
- Mobile application integration
- Secure multi-user cloud deployment
- Expanded sign language vocabulary

## 👨‍💻 Developer

**Sofeen Zaid**

Artificial Intelligence and Machine Learning Student

GitHub: https://github.com/SOFEEN-ZAID

## 🎯 Project Objective

To explore how artificial intelligence and
computer vision can improve accessible
communication and interactive sign language
learning.

---

⭐ SignBridge AI Pro — Bridging Communication
Through Artificial Intelligence.
