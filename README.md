# WasteEye — AI-Based Waste Classifier for Households


> A web application that uses machine learning and computer vision to help Kenyan households classify their waste and receive guidance on correct disposal, in support of Kenya's Sustainable Waste Management Act (2022) and SDG 12: Responsible Consumption and Production.

---


## Overview

Kenya generates approximately 2,400 tonnes of solid waste per day in Nairobi alone, yet fewer than 10% of recyclable materials are actually recycled. A key reason for this is that households lack the practical knowledge and accessible tools to correctly identify and sort their waste at source.

**WasteEye** addresses this problem by allowing a household user to photograph a waste item, upload it through a browser, and receive an instant AI-generated classification along with specific disposal instructions and a map of nearby recycling facilities — all without installing any application.

The system was developed as a final year undergraduate project and forms part of a broader effort to support Kenya's waste management regulatory framework through technology-driven citizen engagement.

---

## Features

| Feature | Description |
|---|---|
| AI Waste Classification | Upload a photo of any waste item and receive an instant category prediction powered by a trained MobileNet model |
| Disposal Guidance | Receive category-specific disposal instructions aligned with Kenya's colour-coded bag system (blue for dry recyclables, green for organic) |
| Recycling Centre Map | View the five nearest recycling facilities on an interactive map based on your GPS location |
| Classification History | Track all your past classifications in a personal dashboard |
| Secure Authentication | Register and log in securely, with passwords protected using pbkdf2 hashing |

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Flask |
| Machine Learning | TensorFlow 2.x, Keras, MobileNet (transfer learning) |
| Database | SQLite (via Python's built-in sqlite3 module) |
| Frontend | Jinja2 templating, Tailwind CSS, JavaScript |
| Model Training | Google Colab (GPU-accelerated) |
| Deployment | Render |
| Version Control | Git / GitHub |


---

## Getting Started

### Prerequisites

Make sure you have the following installed on your machine before proceeding:

- Python 3.10 or higher
- Git

---

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/your-username/WasteEyeV4.git
cd WasteEyeV4
```
### How to Run the Backend

1. **Set Up a Virtual Environment:**
   ```bash
   python -m venv venv
   ```
2. **Activate the Virtual Environment:**
   - **Windows:**
     ```powershell
     .\venv\Scripts\activate
     ```
   - **macOS/Linux:**
     ```bash
     source venv/bin/activate
     ```
3. **Install Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: Ensure `Flask-SQLAlchemy` is installed if not already present in the global/venv environment).*
4. **Compile Tailwind CSS (Optional):**
   ```bash
   npm install
   npm run build:css
   ```
5. **Run the Application:**
   ```bash
   python run.py
   ```
   The backend will start and listen on `http://127.0.0.1:5000/`.
> **Note:** The model file is not included in this repository due to its size. Contact the project author for access.
> 

---

## Database Configuration

- **Database System:** **SQLite**
- **Object-Relational Mapping (ORM):** **Flask-SQLAlchemy**
- **Database File:** Local database stored in the project root as `wasteeye.db`.
- **Database Schema & Models:**
  - **`User`**: Manages user accounts, authentication credentials, and relationships to scan histories and listings.
  - **`Classification`**: Stores the history of image scans, including the predicted category, AI confidence score, timestamp, and a reference to the user.
  - **`DisposalGuidance`**: Contains instructions and color codes for disposing of different classes of waste.
  - **`RecyclingCentre`**: Geolocation coordinates and contact information for recycling facilities.
  - **`WasteListing` & `ListingInterest`**: Power the peer-to-peer community waste marketplace.

---

## Statistics & Impact Dashboard

### The Endpoint for Statistics
The application serves statistics directly to the main dashboard:
- **Route / URL:** `/` (Root page)
- **Method:** `GET`
- **Access Control:** Requires a logged-in user (`@login_required`).
- **Template:** Rendered via `dashboard.html`.

### How Statistics are Retrieved from the Database
When a user loads the dashboard:
1. The backend determines the current logged-in user's `user_id`.
2. It executes a query on the database using Flask-SQLAlchemy:
   ```python
   scans = Classification.query.filter_by(user_id=user_id) \
                               .order_by(Classification.timestamp.desc()).all()
   ```
3. In `get_impact_stats`, the backend processes the array of scans to compute:
   - **Total Scans:** Total items scanned is the length of the retrieved list (`len(scans)`).
   - **Most Common Category:** Calculated by counting occurrences of each category (`predicted_category`) in the scans and identifying the category with the maximum count using:
     ```python
     most_common = max(class_counts, key=class_counts.get)
     ```
   - **Last Found Category:** Retrieved directly from the first element of the list (`scans[0].predicted_category`) due to the descending timestamp ordering of the query.
4. The calculated metrics (`total`, `most_common`, and `last_found`) are injected into the template variables to display on the UI.


---

## How It Works

1. The user registers an account and logs in.
2. They navigate to the upload page and photograph or select an image of a waste item.
3. The Flask server validates the file (type and size) and saves it to `static/uploads/`.
4. The image is resized to 224x224 pixels and normalised before being passed to the MobileNet model.
5. The model returns a confidence score for each of the five waste categories.
6. The category with the highest probability is selected as the prediction, along with its confidence score.
7. The system retrieves the matching disposal guidance from `config.py` and displays it to the user.
8. The classification is saved to the user's history in the SQLite database.
9. The user can then navigate to the map to find the nearest recycling centre based on their GPS location.

---

## Waste Categories

The model classifies waste into five categories:

| Category | Bag Colour | Examples |
|---|---|---|
| Plastic | Blue | Bottles, bags, packaging, containers |
| Metal | Blue | Cans, tins, foil, bottle caps |
| Glass | Blue | Bottles, jars, broken glassware |
| Paper | Blue | Newspapers, cardboard, office paper |
| Organic | Green | Food scraps, fruit peels, garden waste |

Disposal guidance is aligned with Kenya's **Sustainable Waste Management Act (2022)** colour-coded bag system.

---

## API Endpoints

All routes are served by the Flask application. The system uses server-rendered HTML pages rather than a separate REST API.

| Method | Endpoint | Description | Authentication Required |
|---|---|---|---|
| GET | `/` | Landing page | No |
| GET, POST | `/register` | User registration | No |
| GET, POST | `/login` | User login | No |
| POST | `/logout` | End user session | Yes |
| GET, POST | `/classify` | Upload image and run classification | Yes |
| GET | `/result` | View classification result and disposal guidance | Yes |
| GET | `/map` | View recycling centre map based on user location | Yes |
| GET | `/dashboard` | View classification history | Yes |

Protected routes redirect unauthenticated users to the login page.

---

## Model Information

- **Architecture:** MobileNet (transfer learning)
- **Training framework:** TensorFlow 2.x / Keras
- **Training environment:** Google Colab (GPU)
- **Base dataset:** TrashNet (Yang & Thung, 2016) — 2,527 labelled images across six waste categories
- **Additional datasets:** Organic Waste Dataset from Kaggke
- **Input dimensions:** 224 x 224 x 3 (RGB)
- **Output:** Softmax probabilities across 5 categories
- **Model file:** `wasteeye_final_model.keras`

The model was trained using transfer learning on the MobileNet base architecture, with the top layers replaced and fine-tuned for the five-class waste classification task. MobileNet was chosen for its lightweight design, which enables accurate inference on consumer devices without requiring dedicated GPU resources.

---

## Testing

**Functional testing** was conducted manually across 14 test cases covering all functional requirements (FR1 through FR8). All test cases passed.

**Performance testing** measured the end-to-end classification response time across 10 test runs. The system met the target of under 5 seconds for all runs.

**Usability testing** was conducted with a pilot group of Nairobi household users using the System Usability Scale (SUS). The system achieved a score of 81.25, rated as Good usability.

Full test results are documented in Chapter 5 of the project report.

---

## Acknowledgements

- **TrashNet dataset** — Yang, M., & Thung, G. (2016). Classification of trash for recyclability status. Stanford University CS229 Project.
- **MobileNet architecture** — Howard, A. G. et al. (2017). MobileNets: Efficient convolutional neural networks for mobile vision applications. arXiv:1704.04861.
- **Tailwind CSS** — Utility-first CSS framework. https://tailwindcss.com



