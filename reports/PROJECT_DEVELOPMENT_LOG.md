# Project Development Log
## Ecomine Take-Home Assignment â€“ AI/ML Track

This document records the project development process from initial requirement analysis through data preparation, modelling, application development, testing and submission preparation.

**Project:** Mineral Prospectivity Mapping for IOCG Deposits
**Model:** Random Forest Classifier
**Grid resolution:** 2 km
**Coordinate reference system:** EPSG:3577
**Status:** Prototype and exploratory modelling

---


## 1. Initial Project Setup and Requirement Analysis

I started by reviewing the Ecomine Take-Home Assignment brief to understand the expected deliverables and technical requirements.

Before starting development, I divided the assignment into the following main work areas:

1. Understanding and inspecting the supplied geological datasets.
2. Preparing the spatial grid and feature dataset.
3. Mapping known IOCG deposits to grid cells.
4. Developing the mineral prospectivity modelling approach.
5. Performing spatial validation and model evaluation.
6. Comparing machine learning results with Geoscience Australia prospectivity maps.
7. Building an API using FastAPI.
8. Developing a map-based frontend.
9. Integrating an AI analyst to answer questions about project results.
10. Testing, documenting and preparing the project for submission.

I created a project directory named `geomine-mineral-prospectivity` and organised the work into folders for application code, datasets, notebooks, evaluation, frontend and reports.

I also reviewed the assignment requirements to ensure that the GA prospectivity maps would be used only as comparison baselines and not as machine learning input features or training labels.

## 2. Python Environment and Dependency Setup

I initially worked on setting up the project locally on Windows.

I checked the available Python installations and tried different Python versions, including Python 3.10, Python 3.11, Python 3.12, Python 3.13 and Python 3.14 during environment troubleshooting.

I eventually used Python 3.11 for the local application environment.

I created a virtual environment named `.venv` to keep the project dependencies separate from the system Python installation.

I also prepared dependency files:

- `requirements.txt` for the main project environment.
- `requirements-colab.txt` for the Google Colab environment.

The project required libraries for data processing, machine learning, geospatial operations, API development and visualisation.

I checked package installation and imports before proceeding with development.

## 3. Windows Security and Geospatial Library Troubleshooting

One of the major technical challenges was importing compiled geospatial Python libraries on Windows.

I encountered DLL loading errors while trying to import packages such as:

- GeoPandas
- Rasterio
- Pyogrio
- NumPy and related compiled dependencies

The error indicated that Windows Application Control was blocking some files.

I investigated the issue by checking:

- Python version and virtual environment.
- Installed package versions.
- Python package import errors.
- Windows device registration status.
- Windows Device Guard and Code Integrity status.

I used Windows commands such as `dsregcmd /status` and PowerShell CIM queries to inspect the system configuration.

The investigation indicated that Code Integrity enforcement was active.

Because I was using a company laptop, I decided not to disable or bypass its security restrictions.

Instead, I moved the geospatial data preparation and modelling workflow to Google Colab, where I could use the required libraries without changing the laptop's security configuration.

I retained the local Windows environment for developing and running the application components that worked successfully.

## 4. Google Colab Development Workflow

After encountering Windows geospatial library restrictions, I used Google Colab for the geospatial preparation and modelling work.

I prepared a separate dependency file named `requirements-colab.txt` to support the Colab environment.

The Colab workflow was used to work with the supplied geospatial datasets, inspect spatial layers, prepare raster-based features, create the modelling grid, map deposit locations and perform model training and evaluation.

I kept the local application development separate from the geospatial processing workflow.

The generated model artifacts and processed outputs were then used by the local FastAPI application.

This approach allowed me to continue the project without changing the security policies on the company laptop.

## 5. Geospatial Processing and Data Quality Checks

During geospatial data preparation, I performed checks to ensure that the modelling dataset was suitable for further analysis.

The main checks included:

1. Inspecting the available geodatabase layers.
2. Checking spatial reference systems.
3. Checking the geographic extent of the input data.
4. Preparing the projected modelling grid in EPSG:3577.
5. Checking raster coverage across the reference grid.
6. Extracting the 31 feature values for covered grid cells.
7. Checking for missing feature values.
8. Checking for duplicate grid cell identifiers.
9. Mapping deposit coordinates to grid cells.
10. Separating covered cells from cells outside raster coverage.

I retained the distinction between uncovered cells and low-scoring cells because missing spatial coverage does not indicate low mineral prospectivity.

I also kept the GA prospectivity information separate from the machine learning feature dataset to avoid using the comparison baseline as a model input.

## 6. Backend Development Using FastAPI

After completing the modelling work, I developed a local backend using FastAPI.

The purpose of the backend was to load the saved Random Forest model and make the modelling results accessible to the frontend.

I worked on the following backend functionality:

- Loading the saved model artifact.
- Loading the model feature-column information.
- Loading the project metadata and processed results.
- Providing an API health check.
- Providing model and project metadata.
- Retrieving information about selected grid cells.
- Providing cell explanation information where stored explanations were available.
- Returning ranked exploration targets.
- Serving map layer information.
- Accepting questions through the AI analyst endpoint.

The main API routes include:

| Endpoint | Purpose |
|---|---|
| `/health` | Checks whether the API and model are available |
| `/meta` | Returns project and model metadata |
| `/cell` | Retrieves information about a grid cell |
| `/explain` | Retrieves available explanation information |
| `/targets` | Returns ranked exploration targets |
| `/layers/...` | Provides map layer information |
| `/ask` | Accepts questions for the AI analyst |

I used the FastAPI Swagger documentation to inspect and test the available API endpoints.

The local backend was run using Uvicorn.

## 7. Frontend and Interactive Map Development

I developed a browser-based frontend to make the mineral prospectivity results easier to explore.

The frontend used HTML, CSS and JavaScript, with Leaflet for map visualisation.

The main interface features included:

- A mineral prospectivity map.
- A visual representation of model scores.
- Known deposit markers.
- Map layer controls.
- Grid-cell selection.
- Cell information and available explanations.
- A ranked exploration target list.
- A manual prediction interface.
- A connection status indicator for the backend.
- An AI analyst question interface.

I used different map colours to make the prospectivity scores easier to understand.

The interface was connected to the FastAPI backend through API requests.

I also checked that the frontend could load the map and communicate with the running backend.

The frontend was served locally using Python's HTTP server during development.

## 8. AI Analyst and Local LLM Integration

I developed an AI analyst component to allow users to ask questions about the mineral prospectivity project using natural language.

The analyst was designed to use project data and available API functionality rather than generating unsupported geological claims.

I worked on connecting the analyst to the local Ollama environment.

The project used locally available language models during development, including:

- `deepseek-r1:1.5b`
- `gemma3:1b`
- `qwen2:0.5b`
- `gemma:2b`
- `llama3.2:1b`

I also worked on the analyst implementation in `app/analyst.py`.

The intended workflow was:

1. The user submits a question.
2. The analyst identifies the type of information required.
3. The relevant project API functionality is called.
4. The returned project data is used to construct the answer.
5. The analyst provides a response grounded in available information.

I also considered cases where the requested information was not available.

The analyst should not invent drilling results, commodity prices, local explanations or other information that is not supported by the available project data.

The model score should also not be described as a calibrated probability of discovering a deposit.

## 9. AI Analyst Evaluation

I created an evaluation workflow to check whether the AI analyst could answer project-related questions correctly and handle unsupported requests safely.

The evaluation included 10 questions covering areas such as:

- Highest-ranked exploration targets.
- Model evaluation metrics.
- Local cell explanations.
- Drilling information.
- Copper prices.
- Cell coverage.
- GA comparison.
- Interpretation of model scores.

I used the evaluation script `eval/run_eval.py` to run the questions and record the results.

The final evaluation result was:

| Evaluation status | Count |
|---|---:|
| Passed | 10 |
| Failed | 0 |
| Errors | 0 |

Some passing results represented correct limitation handling rather than successful retrieval of unavailable information.

For example, the analyst correctly indicated when drilling information, current copper prices or individual cell explanations were not available.

The evaluation helped check that the analyst could distinguish between supported project information and information that was not available.

## 10. Local Application Testing

After connecting the backend and frontend, I tested the application locally.

I started the FastAPI backend using Uvicorn:

`python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`

I started the frontend separately using:

`python -m http.server 5500 --directory frontend`

The application was accessible through:

- Frontend: `http://127.0.0.1:5500`
- Backend health: `http://127.0.0.1:8000/health`
- API documentation: `http://127.0.0.1:8000/docs`

I checked the following:

- Backend health response.
- Model loading status.
- Feature count.
- Project metadata response.
- Ranked target retrieval.
- AI analyst API response.
- Frontend-to-backend connectivity.
- Map loading and display.
- Target selection and interface behaviour.

The health endpoint returned a healthy status with the model loaded and 31 features available.

I also checked the target endpoint and AI analyst response.

The API returned HTTP 200 for the checks performed.

I attempted to run `pytest`, but interrupted the process after it continued running for an extended period. Therefore, I did not count that attempt as a successful pytest test run.

I separately ran the AI analyst evaluation script, which completed with 10 passed, 0 failed and 0 errors.

## 11. Docker and Deployment Preparation

I prepared Docker-related files to support container-based deployment.

The files created included:

- `Dockerfile`
- `docker-compose.yml`
- `.dockerignore`
- `.env.example`

The Dockerfile was prepared to build the Python API environment.

The Docker Compose configuration defined separate services for the API and frontend.

I also prepared an environment variable configuration for the Ollama endpoint.

During the Docker build and startup attempt, I encountered a Docker engine connection error indicating that the Docker Desktop Linux engine was unavailable.

The error occurred while trying to connect to the Docker API through the Windows named pipe.

As a result, I could not verify a successful Docker build or container deployment.

I continued using the locally running FastAPI backend and frontend, which had already been tested successfully.

Docker deployment therefore remained unverified at this stage.

## 12. Documentation and Project Organisation

I prepared project documentation to explain the implementation, modelling methodology, evaluation results and usage instructions.

The documentation work included:

- `README.md` for project overview and setup instructions.
- `REPORT.md` for the formal modelling report.
- `REPORT.pdf` for the report in PDF format.
- `AI_USAGE.md` for documenting AI-related usage.
- `reports/PROJECT_DEVELOPMENT_LOG.md` for the detailed chronological record of project development.

I also maintained separate folders for the application, data, model artifacts, evaluation results, notebooks and frontend.

I included the required Geoscience Australia attribution:

`Contains data from Geoscience Australia, licensed under CC BY 4.0.`

The attribution was included in the README and application footer.

## 13. Git and Submission Preparation

I prepared the project for version control using Git.

I checked the project structure and Git status to identify files that needed to be tracked.

I also prepared a `.gitignore` file to prevent unnecessary files, such as virtual environments, cache folders and local environment files, from being included in the repository.

The project was on the `master` branch during the initial Git checks.

At that stage, no Git remote repository had been configured.

The remaining submission activities included:

1. Reviewing the files to be committed.
2. Checking for secrets and unnecessary large files.
3. Creating a GitHub repository.
4. Configuring the Git remote.
5. Committing the project files.
6. Pushing the project to GitHub.
7. Checking that the repository was accessible and contained the required files.

These steps should only be marked complete after the repository has been successfully pushed and verified.

## 14. Local Application Startup and Running Instructions

I tested the application locally using two separate PowerShell terminals.

First, I activated the project virtual environment and started the FastAPI backend:

`python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`

In a second terminal, I started the frontend:

`python -m http.server 5500 --directory frontend`

The application was available at:

- Frontend: `http://127.0.0.1:5500`
- Backend health: `http://127.0.0.1:8000/health`
- FastAPI Swagger documentation: `http://127.0.0.1:8000/docs`

Running the frontend and backend separately allowed me to test the API and browser interface together during local development.

The backend and frontend were both accessible successfully during the local application checks.


## 15. API Verification and Observed Responses

I checked the main API functionality using the browser, Swagger documentation and direct API requests.

The health endpoint returned HTTP 200 and reported:

- Status: healthy
- Model loaded: true
- Feature count: 31
- Model type: RandomForestClassifier

I also checked the metadata and ranked-target endpoints.

The `/targets?limit=5` request returned five ranked exploration candidates.

The AI analyst endpoint was tested using a question about the model's ROC-AUC. It returned HTTP 200 and provided the project metric through the relevant project-data function.

The observed ROC-AUC response was approximately 0.9576.

These checks confirmed that the saved model artifacts and processed project results could be accessed by the local backend.

## 16. Exploration Target Selection

I checked the target-ranking functionality exposed by the backend.

The application returned five high-ranked candidate locations based on the available model scores.

The target-selection logic was designed to avoid returning candidates that were too close to known deposits or to one another.

In the checked target results, candidate locations maintained a minimum separation of approximately 10 km from known deposits and other selected candidates.

These locations are model-ranked exploration candidates, not confirmed mineral deposits.

They should be reviewed by geologists before any field investigation or exploration decision.

## 17. AI Analyst Grounding and Unsupported Questions

During development, I focused on making the AI analyst use available project information instead of relying on unsupported assumptions.

The analyst evaluation included questions about model metrics, exploration targets, cell explanations, drilling information, copper prices and other project-related topics.

When information was unavailable, the analyst was expected to communicate the limitation rather than invent an answer.

Examples included:

- Drilling information was not available in the project data.
- Current copper prices were not available through the project API.
- Local SHAP explanations were not stored for every grid cell.
- A cell-specific GA comparison was not available for every requested location.
- Model scores were not calibrated probabilities of discovering a deposit.

The evaluation recorded these limitation-aware responses as successful when the analyst correctly identified that the requested information was unavailable.

This was important for making the analyst more transparent and reliable.

## 18. Automated Evaluation and Test Status

I used the AI analyst evaluation script to check a set of 10 questions.

The evaluation completed with:

- 10 passed
- 0 failed
- 0 errors

I also attempted to run the project using `pytest`.

However, the pytest process continued running for an extended period, so I interrupted it manually.

I therefore did not treat the pytest attempt as a successful test run.

The AI analyst evaluation and the manual API checks were completed separately.

Further automated unit and integration testing would be useful before considering the application production-ready.

## 19. Final Submission Readiness and Remaining Work

After completing the modelling, API, frontend and AI analyst work, I reviewed the project against the assignment deliverables.

The following work had been completed and checked:

- Geospatial feature preparation and modelling outputs.
- Random Forest model training and saved model artifacts.
- Spatial out-of-fold predictions and evaluation results.
- Comparison with the supplied GA prospectivity maps.
- Feature importance and ablation analysis.
- Selected-cell SHAP explanation outputs.
- FastAPI backend development.
- Browser-based map interface.
- AI analyst evaluation with 10 passing cases.
- Local backend and frontend startup.
- README, modelling report and AI usage documentation.
- Docker configuration files.

The following items still required final verification or completion:

1. Verify the final report length against the four-page assignment requirement.
2. Verify the README setup instructions on a clean environment.
3. Complete or verify the architecture diagram.
4. Review the API schemas and OpenAPI documentation.
5. Complete a reliable automated test suite.
6. Verify Docker build and Compose deployment when the Docker engine is available.
7. Review the repository for secrets, unnecessary files and large files.
8. Create and configure the GitHub repository.
9. Commit and push the final project.
10. Verify that the submitted repository is accessible to the reviewer.

I kept these items separate from completed work so that the final submission status would remain accurate.

**Data attribution:** Contains data from Geoscience Australia, licensed under CC BY 4.0.