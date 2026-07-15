from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Any
import os
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, Float, DateTime, Text, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from passlib.context import CryptContext
from jose import jwt, JWTError

DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///./tenderflow.db')
SECRET_KEY=os.getenv('SECRET_KEY','dev-only-change-me')
ALGORITHM='HS256'
engine=create_engine(DATABASE_URL, connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal=sessionmaker(bind=engine, autoflush=False, autocommit=False)
pwd=CryptContext(schemes=['pbkdf2_sha256'], deprecated='auto')

class Base(DeclarativeBase): pass
class Tenant(Base):
    __tablename__='tenants'; id:Mapped[int]=mapped_column(primary_key=True); name:Mapped[str]=mapped_column(String(200)); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class User(Base):
    __tablename__='users'; id:Mapped[int]=mapped_column(primary_key=True); tenant_id:Mapped[int]=mapped_column(ForeignKey('tenants.id')); email:Mapped[str]=mapped_column(String(255),unique=True,index=True); full_name:Mapped[str]=mapped_column(String(200)); password_hash:Mapped[str]=mapped_column(String(255)); role:Mapped[str]=mapped_column(String(80),default='Tenant Admin')
class Tender(Base):
    __tablename__='tenders'; id:Mapped[int]=mapped_column(primary_key=True); tenant_id:Mapped[int]=mapped_column(index=True); reference_number:Mapped[str]=mapped_column(String(120)); title:Mapped[str]=mapped_column(String(300)); client:Mapped[str]=mapped_column(String(250)); tender_type:Mapped[str]=mapped_column(String(30),default='RFP'); source:Mapped[str]=mapped_column(String(100),default='Email Invitation'); deadline:Mapped[str]=mapped_column(String(40),default=''); status:Mapped[str]=mapped_column(String(80),default='EOI Review'); bid_owner:Mapped[str]=mapped_column(String(200),default=''); description:Mapped[str]=mapped_column(Text,default=''); currency:Mapped[str]=mapped_column(String(10),default='AED'); estimated_value:Mapped[float]=mapped_column(Float,default=0)
class Item(Base):
    __tablename__='items'; id:Mapped[int]=mapped_column(primary_key=True); tenant_id:Mapped[int]=mapped_column(index=True); tender_id:Mapped[int]=mapped_column(index=True); kind:Mapped[str]=mapped_column(String(50),index=True); data:Mapped[str]=mapped_column(Text,default='{}'); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Audit(Base):
    __tablename__='audit_logs'; id:Mapped[int]=mapped_column(primary_key=True); tenant_id:Mapped[int]=mapped_column(index=True); event:Mapped[str]=mapped_column(String(200)); details:Mapped[str]=mapped_column(Text,default=''); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
Base.metadata.create_all(engine)

app=FastAPI(title='TenderFlow API',version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173').split(','),allow_credentials=True,allow_methods=['*'],allow_headers=['*'])

def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()

def token_for(user:User):
    return jwt.encode({'sub':str(user.id),'tenant_id':user.tenant_id,'exp':datetime.now(timezone.utc)+timedelta(hours=12)},SECRET_KEY,algorithm=ALGORITHM)

def current_user(authorization:str|None=Header(None), s:Session=Depends(db)):
    if not authorization or not authorization.startswith('Bearer '): raise HTTPException(401,'Authentication required')
    try: payload=jwt.decode(authorization[7:],SECRET_KEY,algorithms=[ALGORITHM]); uid=int(payload['sub'])
    except (JWTError,KeyError,ValueError): raise HTTPException(401,'Invalid or expired token')
    u=s.get(User,uid)
    if not u: raise HTTPException(401,'User not found')
    return u

def audit(s:Session,u:User,event:str,details:str=''):
    s.add(Audit(tenant_id=u.tenant_id,event=event,details=details)); s.commit()

class Register(BaseModel): company_name:str; full_name:str='Workspace Owner'; email:EmailStr; password:str=Field(min_length=8)
class Login(BaseModel): email:EmailStr; password:str
class TenderIn(BaseModel): reference_number:str; title:str; client:str; tender_type:str='RFP'; source:str='Email Invitation'; deadline:str=''; status:str='EOI Review'; bid_owner:str=''; description:str=''; currency:str='AED'; estimated_value:float=0
class PatchTender(BaseModel):
    reference_number:str|None=None; title:str|None=None; client:str|None=None; tender_type:str|None=None; source:str|None=None; deadline:str|None=None; status:str|None=None; bid_owner:str|None=None; description:str|None=None; currency:str|None=None; estimated_value:float|None=None
class GenericIn(BaseModel): data:dict[str,Any]

@app.get('/health')
def health(): return {'status':'ok','service':'TenderFlow API'}
@app.post('/api/auth/register-tenant')
def register(x:Register,s:Session=Depends(db)):
    if s.scalar(select(User).where(User.email==x.email)): raise HTTPException(409,'Email already registered')
    t=Tenant(name=x.company_name); s.add(t); s.flush(); u=User(tenant_id=t.id,email=x.email,full_name=x.full_name,password_hash=pwd.hash(x.password),role='Tenant Admin'); s.add(u); s.commit(); s.refresh(u); audit(s,u,'Tenant created',x.company_name)
    return {'access_token':token_for(u),'token_type':'bearer','user':{'id':u.id,'email':u.email,'full_name':u.full_name,'role':u.role,'tenant_id':u.tenant_id,'company_name':x.company_name}}
@app.post('/api/auth/login')
def login(x:Login,s:Session=Depends(db)):
    u=s.scalar(select(User).where(User.email==x.email))
    if not u or not pwd.verify(x.password,u.password_hash): raise HTTPException(401,'Invalid email or password')
    audit(s,u,'Login'); t=s.get(Tenant,u.tenant_id)
    return {'access_token':token_for(u),'token_type':'bearer','user':{'id':u.id,'email':u.email,'full_name':u.full_name,'role':u.role,'tenant_id':u.tenant_id,'company_name':t.name if t else ''}}
@app.get('/api/auth/me')
def me(u:User=Depends(current_user),s:Session=Depends(db)):
    t=s.get(Tenant,u.tenant_id); return {'id':u.id,'email':u.email,'full_name':u.full_name,'role':u.role,'tenant_id':u.tenant_id,'company_name':t.name if t else ''}
@app.get('/api/dashboard/summary')
def dashboard(u:User=Depends(current_user),s:Session=Depends(db)):
    ts=s.scalars(select(Tender).where(Tender.tenant_id==u.tenant_id)).all(); counts={}
    for t in ts: counts[t.status]=counts.get(t.status,0)+1
    return {'active_tenders':sum(1 for t in ts if t.status not in ['Won','Lost','Closed']), 'submitted_tenders':counts.get('Submitted',0), 'won_tenders':counts.get('Won',0), 'lost_tenders':counts.get('Lost',0), 'pending_approvals':len(s.scalars(select(Item).where(Item.tenant_id==u.tenant_id,Item.kind=='approvals')).all()), 'high_risk_tenders':len(s.scalars(select(Item).where(Item.tenant_id==u.tenant_id,Item.kind=='risk-review')).all())}

def td(t:Tender): return {c.name:getattr(t,c.name) for c in t.__table__.columns}
@app.get('/api/tenders')
def list_tenders(u:User=Depends(current_user),s:Session=Depends(db)): return [td(t) for t in s.scalars(select(Tender).where(Tender.tenant_id==u.tenant_id)).all()]
@app.post('/api/tenders')
def create_tender(x:TenderIn,u:User=Depends(current_user),s:Session=Depends(db)):
    t=Tender(tenant_id=u.tenant_id,**x.model_dump()); s.add(t); s.commit(); s.refresh(t); audit(s,u,'Tender created',t.title); return td(t)
@app.get('/api/tenders/{tender_id}')
def get_tender(tender_id:int,u:User=Depends(current_user),s:Session=Depends(db)):
    t=s.get(Tender,tender_id)
    if not t or t.tenant_id!=u.tenant_id: raise HTTPException(404,'Tender not found')
    return td(t)
@app.patch('/api/tenders/{tender_id}')
def patch_tender(tender_id:int,x:PatchTender,u:User=Depends(current_user),s:Session=Depends(db)):
    t=s.get(Tender,tender_id)
    if not t or t.tenant_id!=u.tenant_id: raise HTTPException(404,'Tender not found')
    for k,v in x.model_dump(exclude_none=True).items(): setattr(t,k,v)
    s.commit(); audit(s,u,'Tender updated',t.title); return td(t)
@app.delete('/api/tenders/{tender_id}')
def delete_tender(tender_id:int,u:User=Depends(current_user),s:Session=Depends(db)):
    t=s.get(Tender,tender_id)
    if not t or t.tenant_id!=u.tenant_id: raise HTTPException(404,'Tender not found')
    s.delete(t); s.commit(); audit(s,u,'Tender archived',str(tender_id)); return {'ok':True}

KINDS={'tasks':'tasks','requirements':'requirements','clarifications':'clarifications','partner-quotes':'partner-quotes','documents':'documents','proposal':'proposal','boq':'boq','approvals':'approvals','risk-review':'risk-review'}
import json

def list_items(kind,tender_id,u,s):
    return [{'id':i.id,'tender_id':i.tender_id,**json.loads(i.data)} for i in s.scalars(select(Item).where(Item.tenant_id==u.tenant_id,Item.tender_id==tender_id,Item.kind==kind)).all()]
def add_item(kind,tender_id,x,u,s):
    i=Item(tenant_id=u.tenant_id,tender_id=tender_id,kind=kind,data=json.dumps(x.data)); s.add(i); s.commit(); s.refresh(i); audit(s,u,f'{kind} created',str(i.id)); return {'id':i.id,'tender_id':tender_id,**x.data}
def patch_item(item_id,x,u,s):
    i=s.get(Item,item_id)
    if not i or i.tenant_id!=u.tenant_id: raise HTTPException(404,'Record not found')
    d=json.loads(i.data); d.update(x.data); i.data=json.dumps(d); s.commit(); audit(s,u,f'{i.kind} updated',str(i.id)); return {'id':i.id,'tender_id':i.tender_id,**d}

for path,kind in KINDS.items():
    def make_list(k):
        def f(tender_id:int,u:User=Depends(current_user),s:Session=Depends(db)): return list_items(k,tender_id,u,s)
        return f
    def make_add(k):
        def f(tender_id:int,x:GenericIn,u:User=Depends(current_user),s:Session=Depends(db)): return add_item(k,tender_id,x,u,s)
        return f
    app.add_api_route(f'/api/tenders/{{tender_id}}/{path}',make_list(kind),methods=['GET'],name=f'list_{kind}')
    app.add_api_route(f'/api/tenders/{{tender_id}}/{path}',make_add(kind),methods=['POST'],name=f'add_{kind}')

PATCH_MAP={'tasks':'tasks','requirements':'requirements','clarifications':'clarifications','partner-quotes':'partner-quotes','documents':'documents','proposal-sections':'proposal','boq':'boq','approvals':'approvals','risk-review':'risk-review'}
for path in PATCH_MAP:
    def make_patch():
        def f(item_id:int,x:GenericIn,u:User=Depends(current_user),s:Session=Depends(db)): return patch_item(item_id,x,u,s)
        return f
    app.add_api_route(f'/api/{path}/{{item_id}}',make_patch(),methods=['PATCH'],name=f'patch_{path}')

@app.post('/api/tenders/{tender_id}/proposal/generate')
def generate_proposal(tender_id:int,u:User=Depends(current_user),s:Session=Depends(db)):
    sections=['Cover Letter','Executive Summary','Company Profile','Understanding of Requirements','Technical Solution','Delivery Methodology','Project Management Approach','Resource Plan','HSE Submission','Quality Submission','Compliance Matrix','Assumptions','Exclusions','Commercial Summary','BOQ','Payment Terms','Appendices']
    out=[]
    for n in sections: out.append(add_item('proposal',tender_id,GenericIn(data={'title':n,'status':'Not Started','completion':0,'content':''}),u,s))
    return out
@app.get('/api/templates')
def templates(u:User=Depends(current_user)): return [{'id':i+1,'name':n,'sections':['Executive Summary','Technical Solution','Commercial Summary','Assumptions','Exclusions']} for i,n in enumerate(['IT Services / Software Provider','Simple RFQ / Supply','Construction / Contracting','Consultancy Services','Website Development Company','Manufacturer / Distributor','Managed Services','Software Licensing','Implementation Services'])]
@app.post('/api/templates')
def add_template(x:GenericIn,u:User=Depends(current_user)): return {'id':999,**x.data}
@app.get('/api/settings/company')
def company(u:User=Depends(current_user),s:Session=Depends(db)): return {'name':s.get(Tenant,u.tenant_id).name}
@app.patch('/api/settings/company')
def company_patch(x:GenericIn,u:User=Depends(current_user),s:Session=Depends(db)):
    t=s.get(Tenant,u.tenant_id); t.name=x.data.get('name',t.name); s.commit(); return {'name':t.name}
@app.get('/api/settings/departments')
def deps(u:User=Depends(current_user)): return ['Bid Management','Technical','HSE','Quality','Commercial','Finance','Legal','Operations','Management']
@app.post('/api/settings/departments')
def deps_add(x:GenericIn,u:User=Depends(current_user)): return x.data
@app.get('/api/settings/users')
def users(u:User=Depends(current_user),s:Session=Depends(db)): return [{'id':x.id,'email':x.email,'full_name':x.full_name,'role':x.role} for x in s.scalars(select(User).where(User.tenant_id==u.tenant_id)).all()]
@app.post('/api/settings/users')
def users_add(x:GenericIn,u:User=Depends(current_user)): return {'id':999,**x.data}
@app.get('/api/audit')
def audits(u:User=Depends(current_user),s:Session=Depends(db)): return [{'id':a.id,'event':a.event,'details':a.details,'created_at':a.created_at.isoformat()} for a in s.scalars(select(Audit).where(Audit.tenant_id==u.tenant_id).order_by(Audit.id.desc())).all()]
