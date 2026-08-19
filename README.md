# Diversio HRIS Import Preview

A small Django web application to preview an HRIS CSV import, validating employees, discovering roots, counting managers, and detecting reporting cycles.

## Setup and Run Instructions

1.  **Ensure Python is installed** (3.10+ recommended).
2.  **Navigate to the project directory** (the one containing this README and `manage.py`).
3.  **Create a virtual environment**:
    ```bash
    python -m venv venv
    ```
4.  **Activate the virtual environment**:
    *   Windows: `.\venv\Scripts\activate`
    *   macOS/Linux: `source venv/bin/activate`
5.  **Install dependencies**:
    ```bash
    pip install django
    ```
6.  **Run the development server**:
    ```bash
    python manage.py runserver
    ```
7.  **Access the application** at `http://127.0.0.1:8000/`. You will be automatically redirected to the preview upload page.

## Test Instructions

To run the automated tests, ensure you are in the active virtual environment and run:

```bash
python manage.py test preview
```

This will run the tests defined in `preview/tests.py`, verifying parsing, cycle detection, identity validation, and conflicting manager resolution.

## Assumptions and Known Limitations

### Assumptions
*   The uploaded file is small enough to fit into memory and be parsed synchronously in a single request. For a file with 100,000 employees, the space and time complexity is $O(N)$. Memory usage should be a few megabytes, which fits well within standard web request limits. However, for substantially larger files, an asynchronous background task (e.g., Celery) might be needed to avoid request timeouts.
*   The first row of the CSV is always assumed to be the header row.
*   Invalid manager relationships do not cause the employee to be dropped entirely (they are still accepted), but they simply result in no manager being assigned to them for the session.

### Known Limitations
*   No database persistence. If you refresh the page or lose the result screen, you have to re-upload.
*   Cyclic dependencies are resolved and extracted, but this doesn't invalidate the relationships or block the users. It just flags them as cyclic in a separate table.
*   Basic HTML interface without any CSS framework or client-side JavaScript enhancements.

## Approximate Time Spent

*   10 minutes planning the application structure and constraints.
*   25 minutes implementing the core validation, directed graph manager resolution, and cycle detection.
*   10 minutes building the Django views and frontend HTML template.
*   10 minutes writing and refining unit tests.
*   (Total coding time: ~55 minutes)

## AI Tools Used

I used Google Gemini 3.1 Pro via a coding agent to assist in building this application. 
*   **Accepted Suggestion:** I utilized the AI's ability to scaffold the initial Django app, build out the `analyzer.py` parsing logic from my prompt, and write unit tests rapidly. The AI's quick suggestion for cycle detection using a path array (`path_visited` mapping nodes to index) was particularly clean and efficient ($O(N)$), so I accepted it rather than using a more complex algorithm.
*   **Changed/Rejected Suggestion:** Initially, the AI didn't distinguish between an employee being *in* a cycle versus *reporting into* a cycle. I corrected the implementation by ensuring that when a cycle is detected, only nodes in the current path that occur *after* or at the same point the duplicate was seen are flagged, properly satisfying the edge case.
