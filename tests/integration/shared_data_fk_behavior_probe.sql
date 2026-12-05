\set ON_ERROR_STOP on
BEGIN;
CREATE SCHEMA closure_shared_probe;
CREATE TABLE closure_shared_probe.users (
  id text PRIMARY KEY
);
INSERT INTO closure_shared_probe.users(id) VALUES ('A'),('B'),('C');

-- Business Club style: both participant columns are mandatory and CASCADE.
CREATE TABLE closure_shared_probe.meetings (
  id integer PRIMARY KEY,
  organizer_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE,
  invitee_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE
);
INSERT INTO closure_shared_probe.meetings VALUES (1,'A','B');

-- Request style: both parties mandatory and CASCADE.
CREATE TABLE closure_shared_probe.requests (
  id integer PRIMARY KEY,
  sender_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE,
  recipient_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE,
  status text NOT NULL DEFAULT 'pending'
);
INSERT INTO closure_shared_probe.requests(id,sender_id,recipient_id) VALUES (1,'A','B');

-- Invitation history: member can be removed, but deleting inviter is blocked.
CREATE TABLE closure_shared_probe.project_members (
  id integer PRIMARY KEY,
  user_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE,
  invited_by text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE NO ACTION
);
INSERT INTO closure_shared_probe.project_members VALUES (1,'B','A');

-- Night Exchange offer: reviewer may be nullified, but sender/recipient cascade.
CREATE TABLE closure_shared_probe.offers (
  id integer PRIMARY KEY,
  sender_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE,
  recipient_id text NOT NULL REFERENCES closure_shared_probe.users(id) ON DELETE CASCADE,
  reviewer_id text REFERENCES closure_shared_probe.users(id) ON DELETE SET NULL
);
INSERT INTO closure_shared_probe.offers VALUES (1,'A','B','C');

DO $$
BEGIN
  -- The schema must reject nullifying mandatory participant roles.
  BEGIN
    UPDATE closure_shared_probe.meetings SET organizer_id = NULL WHERE id = 1;
    RAISE EXCEPTION 'FAIL: mandatory meeting participant accepted NULL';
  EXCEPTION WHEN not_null_violation THEN
    RAISE NOTICE 'PASS: mandatory meeting participant cannot be NULL';
  END;

  -- SET NULL reviewer is safe for the row itself when the reviewer is not a party.
  DELETE FROM closure_shared_probe.users WHERE id = 'C';
  IF NOT EXISTS (
    SELECT 1 FROM closure_shared_probe.offers
    WHERE id=1 AND sender_id='A' AND recipient_id='B' AND reviewer_id IS NULL
  ) THEN
    RAISE EXCEPTION 'FAIL: reviewer SET NULL did not preserve offer';
  END IF;
  RAISE NOTICE 'PASS: nullable reviewer SET NULL preserves shared offer';

  -- NO ACTION invitation history blocks deletion of inviter A.
  BEGIN
    DELETE FROM closure_shared_probe.users WHERE id = 'A';
    RAISE EXCEPTION 'FAIL: inviter deletion unexpectedly succeeded';
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE 'PASS: NO ACTION invitation reference blocks inviter deletion';
  END;

  -- Deleting A after removing invitation record cascades whole bilateral objects.
  DELETE FROM closure_shared_probe.project_members WHERE id=1;
  DELETE FROM closure_shared_probe.users WHERE id='A';
  IF EXISTS (SELECT 1 FROM closure_shared_probe.meetings WHERE id=1)
     OR EXISTS (SELECT 1 FROM closure_shared_probe.requests WHERE id=1)
     OR EXISTS (SELECT 1 FROM closure_shared_probe.offers WHERE id=1) THEN
    RAISE EXCEPTION 'FAIL: expected bilateral CASCADE behavior not observed';
  END IF;
  RAISE NOTICE 'PASS: CASCADE deletes bilateral object; closure orchestrator must block this path to protect B';
END $$;
ROLLBACK;
