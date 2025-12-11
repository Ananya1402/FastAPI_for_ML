from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional

app = FastAPI()

class Patient(BaseModel):
    id: Annotated[str, Field(..., description="id of patient", example="P001")]
    name: Annotated[str, Field(..., description="name of patient")]
    city: Annotated[str, Field(..., description="city of patient")]
    age: Annotated[int, Field(..., gt=0, lt=120, description="age of patient")]
    gender: Annotated[Literal['male', 'female', 'other'], Field(..., description="gender of patient")]
    height: Annotated[float, Field(..., gt=0, description="height of patient in metres")]
    weight: Annotated[float, Field(..., gt=0, description="weight of patient in kg")]

    @computed_field
    @property
    def bmi(self)->float:
        return round(self.weight/(self.height**2), 2)
    
    @computed_field
    @property
    def verdict(self)->str:
        if self.bmi<18.5:
            return 'Underweight'
        elif self.bmi<30:
            return 'Normal'
        return 'Overweight'

class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None, description="name of patient")]
    city: Annotated[Optional[str], Field(default=None, description="city of patient")]
    age: Annotated[Optional[int], Field(default=None, gt=0, lt=120, description="age of patient")]
    gender: Annotated[Optional[Literal['male', 'female', 'other']], Field(default=None, description="gender of patient")]
    height: Annotated[Optional[float], Field(default=None, gt=0, description="height of patient in metres")]
    weight: Annotated[Optional[float], Field(default=None, gt=0, description="weight of patient in kg")]



#utility functions
def load_data():
    with open('patients.json', 'r') as f:
        data = json.load(f)

    return data

def save_data(data):
    with open('patients.json', 'w') as f:
        json.dump(data, f)

@app.get("/")
def hello():
    return {'message':'Patient management system API'}

@app.get("/about")
def about():
    return {'message': 'A fully functional API to manager your patient records'}

@app.get("/view")
def view():
    data = load_data()
    return data

@app.get("/view/{patient_id}")
def view_patient(patient_id:str = Path(..., description='ID of the patient in DB', example='P001')):
    #load all patients
    data = load_data()
    if patient_id in data:
        return data[patient_id]
    # return {'error':'Patient not found'}
    raise HTTPException(status_code=404, detail='Patient not found')

@app.get("/sort")
def sort_patients(sort_by: str = Query(..., description='Sort on the basis of height, weight, or bmi'),
                  order: str = Query('asc', description='Sort in ascending (asc) or descending (desc) order')):
    valid_fields = ['height', 'weight', 'bmi']
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Invalid field, select from {valid_fields}')
    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail=f'Invalid field, select either asc or desc')
    data = load_data()
    sort_order = True if order=='desc' else False
    sorted_data = sorted(data.values(), key = lambda x: x.get(sort_by, 0), reverse=sort_order)
    return sorted_data


@app.post('/create')
def create_patient(patient:Patient):
    data = load_data()
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exists')
    
    data[patient.id]= patient.model_dump(exclude=['id'])

    save_data(data)

    return JSONResponse(status_code=201, content={'message':'new patient created and saved!'})

@app.put('/edit/{patient_id}')
def update_patient(patient_id:str, patient_update: PatientUpdate):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    existing_patient_info = data[patient_id]
    updated_patient_info = patient_update.model_dump(exclude_unset=True) # we need only the fields given by user
    
    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value

    #convert existing_patient_info into a pydantic object so that 
    #bmi and verdict can be calculated automatically
    existing_patient_info['id'] = patient_id
    patient_object = Patient(**existing_patient_info)
    patient_object_dict = patient_object.model_dump(exclude='id')
    data[patient_id] = patient_object_dict
    save_data(data)

    return JSONResponse(status_code=200, content={'message':'Patient updated successfully'})

@app.delete('/delete/{patient_id}')
def delete(patient_id:str):
    data = load_data()
    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    del data[patient_id]
    save_data(data)
    return JSONResponse(status_code=200, content='Patient deleted successfully') 

