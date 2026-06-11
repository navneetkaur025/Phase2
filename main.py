from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from bs4 import BeautifulSoup

app = FastAPI()

students = {}


class HistoryRecord(BaseModel):
    course_code: str
    term: str
    credits_earned: int
    status: str


class HistoryUpdate(BaseModel):
    history: list[HistoryRecord]


class PlannedCourse(BaseModel):
    course_code: str
    term: str


class PlanRequest(BaseModel):
    planned_courses: list[PlannedCourse]


@app.get("/")
def home():
    return {"message": "API Working"}


@app.post("/api/v1/students/{student_id}/history/import", status_code=201)
async def import_history(student_id: str, file: UploadFile = File(...)):

    content = await file.read()
    soup = BeautifulSoup(content, "html.parser")

    courses = []

    for table in soup.find_all("table"):
        rows = table.find_all("tr")

        for row in rows[1:]:
            cells = row.find_all(["td", "th"])

            if len(cells) < 6:
                continue

            status = cells[0].get_text(strip=True)
            course_code = cells[1].get_text(strip=True)
            term = cells[4].get_text(strip=True)
            credits_text = cells[5].get_text(strip=True)

            if status not in ["Completed", "In-Progress", "Attempted"]:
                continue

            if term == "":
                continue

            try:
                credits = int(float(credits_text))
            except:
                credits = 0

            courses.append({
                "course_code": course_code,
                "term": term,
                "credits_earned": credits,
                "status": status
            })

    dedup = {}

    for course in courses:
        key = (course["course_code"], course["term"])

        if key not in dedup:
            dedup[key] = course
        else:
            if course["credits_earned"] > dedup[key]["credits_earned"]:
                dedup[key] = course

    history = list(dedup.values())

    students[student_id] = {
        "history": history,
        "plan": []
    }

    return {
        "status": "success",
        "past_courses_imported": len(history)
    }


@app.put("/api/v1/students/{student_id}/history")
def update_history(student_id: str, data: HistoryUpdate):

    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")

    students[student_id]["history"] = [
        item.model_dump() for item in data.history
    ]

    return {
        "status": "success",
        "message": "Academic history updated successfully"
    }


@app.delete("/api/v1/students/{student_id}/history")
def delete_history(student_id: str):

    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")

    students[student_id]["history"] = []

    return {"status": "success"}


@app.post("/api/v1/students/{student_id}/plan")
def save_plan(student_id: str, data: PlanRequest):

    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")

    students[student_id]["plan"] = [
        item.model_dump() for item in data.planned_courses
    ]

    return {
        "status": "success",
        "planned_courses_saved": len(data.planned_courses)
    }


@app.put("/api/v1/students/{student_id}/plan")
def replace_plan(student_id: str, data: PlanRequest):

    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")

    students[student_id]["plan"] = [
        item.model_dump() for item in data.planned_courses
    ]

    return {
        "status": "success",
        "planned_courses_saved": len(data.planned_courses)
    }


@app.delete("/api/v1/students/{student_id}/plan")
def delete_plan(student_id: str):

    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")

    students[student_id]["plan"] = []

    return {"status": "success"}


@app.get("/api/v1/students/{student_id}/profile")
def get_profile(student_id: str):

    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")

    return {
        "student_id": student_id,
        "history": students[student_id]["history"],
        "plan": students[student_id]["plan"]
    }