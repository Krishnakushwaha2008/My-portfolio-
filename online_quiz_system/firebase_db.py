"""
firebase_db.py
============================================================
Firebase / Cloud Firestore helper for the Online Quiz System.
------------------------------------------------------------
This module hides all the Firebase Admin SDK details behind a few
small, easy-to-read helper functions so that app.py can work with
"collections" and "documents" without repeating boilerplate.

Firestore data model (collections instead of SQL tables):

  users      -> { name, email, password, role, created_at }
  quizzes    -> { title, description, category, duration,
                  total_marks, passing_marks, created_at }
  questions  -> { quiz_id, question_text, option_a..d,
                  correct_answer, marks }
  results    -> { user_id, quiz_id, score, total_marks,
                  percentage, status, attempted_at }
  answers    -> { result_id, question_id, selected_answer, is_correct }

Notes for beginners:
  * Firestore has no fixed schema and no foreign keys, so we store
    the related document id (e.g. quiz_id) as a plain string field
    and filter on it ourselves.
  * Every document has an auto-generated string id. Our helpers copy
    that id into the returned dict as "id" so the templates keep
    working exactly like the old MySQL version.
============================================================
"""

import firebase_admin
from firebase_admin import credentials, firestore

from config import Config

# ------------------------------------------------------------
# Initialise the Firebase app exactly once.
# ------------------------------------------------------------
_db = None


def init_firebase():
    """
    Initialise the Firebase Admin SDK and return a Firestore client.
    Safe to call multiple times -> it only initialises once.
    """
    global _db
    if _db is not None:
        return _db

    # Avoid "app already exists" errors if init runs twice (e.g. reloader).
    if not firebase_admin._apps:
        cred = credentials.Certificate(Config.FIREBASE_CREDENTIALS)
        firebase_admin.initialize_app(cred)

    _db = firestore.client()
    return _db


def get_db():
    """Return the shared Firestore client (initialising if needed)."""
    return init_firebase()


# ------------------------------------------------------------
# Generic document helpers
# ------------------------------------------------------------
def _with_id(doc):
    """Turn a Firestore document snapshot into a plain dict with its id."""
    if not doc.exists:
        return None
    data = doc.to_dict()
    data["id"] = doc.id
    return data


def add_doc(collection, data):
    """
    Insert a new document into a collection.
    Returns the new document's string id (like MySQL's lastrowid).
    """
    ref = get_db().collection(collection).document()
    ref.set(data)
    return ref.id


def get_doc(collection, doc_id):
    """Fetch a single document by id -> dict (with 'id') or None."""
    if not doc_id:
        return None
    doc = get_db().collection(collection).document(str(doc_id)).get()
    return _with_id(doc)


def update_doc(collection, doc_id, data):
    """Update fields of an existing document."""
    get_db().collection(collection).document(str(doc_id)).update(data)


def delete_doc(collection, doc_id):
    """Delete a single document by id."""
    get_db().collection(collection).document(str(doc_id)).delete()


def get_all(collection, order_by=None, direction="DESC", limit=None):
    """
    Return every document in a collection as a list of dicts.

    order_by  -> field name to sort by (optional)
    direction -> 'ASC' or 'DESC'
    limit     -> max number of documents (optional)
    """
    ref = get_db().collection(collection)
    if order_by:
        dir_const = (
            firestore.Query.DESCENDING
            if direction.upper() == "DESC"
            else firestore.Query.ASCENDING
        )
        ref = ref.order_by(order_by, direction=dir_const)
    if limit:
        ref = ref.limit(limit)
    return [_with_id(d) for d in ref.stream()]


def query_where(collection, field, value, order_by=None, direction="DESC"):
    """
    Return all documents where `field == value`.
    Sorting is done in Python (not Firestore) so we don't force the
    user to create composite indexes for this small project.
    """
    ref = get_db().collection(collection).where(field, "==", value)
    rows = [_with_id(d) for d in ref.stream()]
    if order_by:
        rows.sort(
            key=lambda r: r.get(order_by) or 0,
            reverse=(direction.upper() == "DESC"),
        )
    return rows


def find_one(collection, field, value):
    """Return the first document where `field == value`, or None."""
    ref = get_db().collection(collection).where(field, "==", value).limit(1)
    docs = list(ref.stream())
    return _with_id(docs[0]) if docs else None


def count(collection, field=None, value=None):
    """
    Count documents in a collection, optionally filtered by field == value.
    Kept simple (streams and counts) since data volume is small.
    """
    ref = get_db().collection(collection)
    if field is not None:
        ref = ref.where(field, "==", value)
    return sum(1 for _ in ref.stream())


# A single timestamp helper so every module uses the same format.
SERVER_TIMESTAMP = firestore.SERVER_TIMESTAMP
