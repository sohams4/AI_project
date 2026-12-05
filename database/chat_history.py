
from sqlalchemy import text
from database.db_connection import engine


# ==========================================
# SAVE CONVERSATION
# ==========================================

def save_conversation(session_id, question, answer, sql):

    query = text("""
        INSERT INTO public."ChatHistory"
        (session_id, question, answer, generated_sql)
        VALUES (:session_id, :question, :answer, :sql)
    """)

    with engine.begin() as connection:
        connection.execute(
            query,
            {
                "session_id": session_id,
                "question": question,
                "answer": answer,
                "sql": sql
            }
        )


# ==========================================
# LOAD CONVERSATIONS
# ==========================================

def load_conversations(session_id):

    query = text("""
        SELECT
            id,
            question,
            answer,
            generated_sql,
            created_at
        FROM public."ChatHistory"
        WHERE session_id = :session_id
        ORDER BY created_at ASC, id ASC
    """)

    with engine.connect() as connection:

        result = connection.execute(
            query,
            {"session_id": session_id}
        )

        return [
            dict(row._mapping)
            for row in result
        ]


# ==========================================
# DELETE CONVERSATIONS
# ==========================================

def delete_conversations(session_id):

    query = text("""
        DELETE FROM public."ChatHistory"
        WHERE session_id = :session_id
    """)

    with engine.begin() as connection:
        connection.execute(
            query,
            {"session_id": session_id}
        )
