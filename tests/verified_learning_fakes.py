"""DB-API contract fake; reuses existing Quan lifecycle/evidence cursor fixtures."""
from datetime import datetime
import json
from test_quiz_lifecycle import MemoryConnection, MemoryCursor, EvidenceCursor, Row


class LearningConnection(MemoryConnection):
    def cursor(self): return LearningCursor(self)


class LearningCursor(MemoryCursor):
    def execute(self, sql, *values):
        statement=" ".join(sql.split()); s=self.conn.state
        if statement.startswith("SELECT TOP (100) topic, questions_json, context_json FROM dbo.QuizDefinitions"):
            course,difficulty,*topics=values
            self.result=[Row((row[1],row[3],row[4])) for row in s["definitions"].values()
                if row[0]==course and row[2]==difficulty and row[1] in topics and row[4] is not None]
        elif statement.startswith("SELECT DISTINCT a.question_id FROM dbo.QuizAnswers"):
            course,student,*topics=values
            self.result=[Row((question_id,)) for (attempt_id,question_id),(selected,correct) in s["answers"].items()
                for attempt in [s["attempts"].get(attempt_id,{})]
                for definition in [s["definitions"].get(attempt.get("quiz_id"),())]
                if attempt.get("course_id")==course and attempt.get("student_id")==student
                and attempt["status"]=="SUBMITTED" and len(definition)>1 and (not topics or definition[1] in topics)]
        elif statement.startswith("SELECT a.payload_json,r.rating,r.reviewed_at"):
            self.result=[]
            for (kind,card),(owner,course,payload) in s["bindings"].items():
                if kind=="flashcard" and (owner,course)==values:
                    latest=max((r for r in s["reviews"].values() if r[:2]==(owner,card)),
                               key=lambda r:r[3],default=(None,)*4)
                    self.result.append(Row((payload,latest[2],latest[3])))
        elif statement.startswith("SELECT a.attempt_id,d.topic,d.questions_json,x.question_id"):
            rows=[]
            for attempt_id,attempt in s["attempts"].items():
                if (attempt["student_id"],attempt["course_id"],attempt["status"])!=(values[0],values[1],"SUBMITTED"):
                    continue
                definition=s["definitions"].get(attempt["quiz_id"])
                if not definition or definition[0]!=attempt["course_id"]: continue
                receipt=s["bindings"].get(("quiz",attempt["quiz_id"]))
                payload=receipt[2] if receipt and receipt[:2]==values else None
                for (answer_attempt,question_id),(selected,correct) in s["answers"].items():
                    if answer_attempt==attempt_id:
                        rows.append(Row((attempt_id,definition[1],definition[3],question_id,selected,correct,
                                         attempt.get("submitted_at"),definition[4],payload)))
            self.result=rows
        elif statement.startswith("SELECT r.flashcard_id,f.topic,r.rating,r.reviewed_at,f.created_at,f.artifact_json,v.payload_json"):
            self.result=[Row((review[1],s["cards"][review[1]][1],review[2],review[3],
                              s["cards"][review[1]][3] if len(s["cards"][review[1]])>3 else datetime.min,
                              s["cards"][review[1]][2],receipt[2] if receipt and receipt[:2]==values else None))
                         for review in s["reviews"].values()
                         for receipt in [s["bindings"].get(("flashcard",review[1]))]
                         if review[0]==values[0] and s["cards"].get(review[1],(None,))[0]==values[1]]
        elif statement.startswith("SELECT topic,mastery_score,mastery_level,confidence_level,evidence_count,last_updated_at FROM dbo.TopicMastery"):
            self.result=[]
        elif statement.startswith("UPDATE dbo.VerifiedLearningArtifacts SET payload_json="):
            payload,identifier,owner,course,original=values
            row=s["bindings"].get(("study_plan",identifier))
            self.rowcount=int(row is not None and row==(owner,course,original))
            if self.rowcount: s["bindings"][("study_plan",identifier)]=(owner,course,payload)
        elif statement.startswith("SELECT MAX(b.updated_at) FROM dbo.ReviewBatchCards"):
            rows=[batch[6] for batch_id,card_id,_ in s.get("batch_cards",set()) if card_id==values[0]
                  for batch in [s["batches"][batch_id]] if batch[1:4]==(values[1],values[2],"READY")]
            self.result=Row((max(rows),)) if rows else Row((None,))
        elif "ReviewBatches" in statement:
            s.setdefault("batches",{})
            if statement.startswith("SELECT batch_id,owner_ref"):
                found=next(((batch,row) for batch,row in s["batches"].items() if row[0]==values[0]),None)
                self.result=Row((found[0],found[1][1],found[1][2],found[1][3],found[1][6])) if found else None
            elif statement.startswith("SELECT owner_ref,course_id,status,lease_id"):
                row=s["batches"].get(values[0]); self.result=Row((row[1],row[2],row[3],row[4],row[5])) if row else None
            elif statement.startswith("INSERT INTO"):
                batch,attempt,owner,course,lease,provenance,created,updated=values
                if any(row[0]==attempt for row in s["batches"].values()): raise RuntimeError("duplicate attempt")
                s["batches"][batch]=(attempt,owner,course,"PENDING",lease,provenance,datetime.utcnow())
            elif statement.startswith("UPDATE"):
                if "status='FAILED'" in statement:
                    _,batch,owner,course,lease=values; old=s["batches"][batch]
                    self.rowcount=int(old[1:3]==(owner,course) and old[3]=="PENDING" and old[4]==lease)
                    if self.rowcount: s["batches"][batch]=(old[0],old[1],old[2],"FAILED",None,old[5],datetime.utcnow())
                elif "status='PENDING'" in statement:
                    lease,_,batch=values; old=s["batches"][batch]; s["batches"][batch]=(old[0],old[1],old[2],"PENDING",lease,old[5],datetime.utcnow())
                elif "status='READY'" in statement:
                    provenance,_,batch,lease=values; old=s["batches"][batch]; self.rowcount=int(old[4]==lease); s["batches"][batch]=(old[0],old[1],old[2],"READY",None,provenance,datetime.utcnow())
        elif statement.startswith("SELECT COUNT(*) FROM dbo.QuizAttempts"):
            self.result=Row((sum(item["student_id"]==values[0] and item["course_id"]==values[1] and item["status"]=="SUBMITTED" for item in s["attempts"].values()),))
        elif statement.startswith("SELECT COUNT(*) FROM dbo.FlashcardReviews"):
            self.result=Row((sum(review[0]==values[0] and s["cards"].get(review[1],(None,))[0]==values[1] for review in s["reviews"].values()),))
        elif "ReviewBatchCards" in statement:
            s.setdefault("batch_cards",set())
            if statement.startswith("INSERT INTO"):
                if s.get("fail_batch_card"): raise RuntimeError("injected batch mapping failure")
                membership=(values[0],values[1])
                if any(item[:2]==membership for item in s["batch_cards"]): raise RuntimeError("duplicate membership")
                s["batch_cards"].add((*membership,values[2]))
        elif "VerifiedLearningArtifacts" in statement:
            if statement.startswith("INSERT INTO"):
                if "VALUES ('flashcard'" in statement:
                    kind="flashcard"; identifier,owner,course,payload=values
                else:
                    kind,identifier,owner,course,payload=values
                if (kind,identifier) in s["bindings"]: raise RuntimeError("duplicate artifact")
                s["bindings"][(kind,identifier)]=(owner,course,payload)
            elif statement.startswith("SELECT owner_ref"):
                row=s["bindings"].get(tuple(values)); self.result=Row(row) if row else None
            elif statement.startswith("SELECT TOP (1) payload_json"):
                matches=[Row((row[2],)) for (kind,_),row in s["bindings"].items()
                         if kind=="study_plan" and row[:2]==values]
                self.result=matches[-1] if matches else None
            elif statement.startswith("SELECT TOP"):
                kind,owner,course=values
                self.result=[Row((identifier,row[2])) for (k,identifier),row in reversed(s["bindings"].items()) if k==kind and row[:2]==(owner,course)]
            elif statement.startswith("DELETE"):
                owner,course=values
                s["bindings"]={key:row for key,row in s["bindings"].items() if not (key[0]=="chat" and row[:2]==(owner,course))}
        elif statement.startswith("SELECT quiz_id,student_id"):
            a=s["attempts"].get(values[0]); self.result=Row((a["quiz_id"],a["student_id"],a["course_id"],a["status"])) if a else None
        elif statement.startswith("SELECT question_id,selected_option_id"):
            self.result=[Row((question,selected,correct)) for (attempt,question),(selected,correct) in s["answers"].items() if attempt==values[0]]
        elif any(table in statement for table in ("dbo.Flashcards","dbo.FlashcardReviews","dbo.LearningEvents","dbo.TopicMastery")):
            EvidenceCursor.execute(self,statement,*values)
        else:
            MemoryCursor.execute(self,statement,*values)
            if statement.startswith("SELECT quiz_id, status") and self.result is not None:
                a=s["attempts"][values[0]]
                self.result=Row((a["quiz_id"],a["status"],a["student_id"],a["course_id"]))
        return self
    def fetchall(self): return self.result or []
