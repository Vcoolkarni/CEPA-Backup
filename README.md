# Cepa🧅
### AI-Powered Onion Quality Assessment and Grading System

Cepa is an AI-powered onion quality assessment system that combines **computer vision, machine learning, mobile application development, backend services, and IoT-based environmental monitoring** to make onion inspection more systematic and data-driven.

The system analyzes onion images, performs segmentation and defect detection, measures onion size, and classifies quality into Grade A and URS categories. It also supports batch-level assessment and digital report generation through a mobile application.

## Overview

Traditional onion quality assessment often relies on manual inspection, which can be subjective and time-consuming. Cepa aims to streamline this process through an integrated AI-based assessment pipeline.

The system consists of three primary components:

- **AI Engine:** Image segmentation, defect detection, size measurement, and quality grading.
- **Mobile Application:** Image-based assessment, inspection history, batch management, and report viewing.
- **IoT Monitoring:** Environmental and gas-response monitoring through connected sensors.

## Key Features

### 1. AI-Based Onion Assessment
- Onion segmentation using YOLO11.
- Visual defect detection using YOLOv8n.
- Reference-based physical size measurement.
- Quality classification based on size and detected defects.
- Grade A and URS categorization.

### 2. Batch Processing and Reporting
- Process onion images for batch-level assessment.
- Aggregate individual assessment results.
- Generate structured JSON reports.
- Generate printable HTML reports.
- Provide quality summaries for inspected batches.

### 3. Mobile Application
- Built using Flutter and Dart.
- Image-based onion inspection.
- Display AI assessment results.
- Batch management and inspection history.
- Digital report access.

### 4. IoT-Based Environmental Monitoring
Cepa integrates an ESP8266-based sensor module with:
- MQ-135 gas sensor
- DHT11 temperature and humidity sensor
- Firebase Realtime Database

Sensor readings are transmitted to Firebase and made available to the mobile application for environmental monitoring.

## System Architecture

```text
                  ONION IMAGE
                       |
                       v
              IMAGE PREPROCESSING
                       |
                       v
              YOLO11 SEGMENTATION
                       |
                       v
                SIZE MEASUREMENT
                       |
                       v
             YOLOv8n DEFECT DETECTION
                       |
                       v
                QUALITY ENGINE
                       |
                       v
              GRADE A / URS
                       |
                       v
               BATCH AGGREGATION
                       |
             +---------+---------+
             |                   |
             v                   v
        JSON REPORT         HTML REPORT
             |                   |
             +---------+---------+
                       |
                       v
                 FLUTTER APP
```

### IoT Data Flow

```text
ESP8266
   |
   +---- MQ-135
   |
   +---- DHT11
   |
   v
Firebase Realtime Database
   |
   v
Cepa Mobile Application
   |
   v
Environmental Monitoring
```

## Technology Stack

| Component | Technologies |
|---|---|
| Programming | Python, Dart |
| Computer Vision | OpenCV, YOLO11, YOLOv8n, Ultralytics |
| Backend | FastAPI |
| Mobile Application | Flutter |
| Database | PostgreSQL |
| Realtime Data | Firebase Realtime Database |
| Hardware | ESP8266, MQ-135, DHT11 |
| Reports | JSON, HTML |

## Project Structure

The system is organized into independent components for image processing, backend services, mobile application functionality, and hardware integration.

The repository structure and module-specific documentation should reflect the actual source files included in this repository.

## Development

Cepa was independently designed and developed, covering the AI pipeline, backend integration, mobile application, and IoT connectivity.

The development process involved:
- Designing the end-to-end system architecture.
- Developing and integrating computer vision models.
- Implementing image processing and quality assessment logic.
- Building backend APIs and report-generation services.
- Developing the Flutter mobile application.
- Integrating hardware sensors with Firebase.
- Testing and debugging the integrated system.

## Future Improvements

- Expand and improve defect detection capabilities.
- Improve physical size measurement through additional calibration.
- Enhance model performance using larger and more diverse image datasets.
- Extend batch analytics and historical quality insights.
- Improve environmental monitoring and sensor-based analysis.

## Author

**Vaishnav Kulkarni**

- GitHub: [@Vcoolkarni](https://github.com/Vcoolkarni)
- LinkedIn: [Vaishnav Kulkarni](https://www.linkedin.com/in/vaishnav-kulkarni)

---

*Cepa brings computer vision, mobile technology, and IoT together to make agricultural quality assessment more consistent, accessible, and data-driven.*
