CREATE TABLE autro_messages (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sender_id uuid NOT NULL,
  name text NOT NULL,
  color text NOT NULL,
  kind text NOT NULL CHECK (kind IN ('text', 'image', 'audio', 'file')),
  body text,
  attachment_id uuid UNIQUE,
  filename text,
  mime_type text,
  created_at timestamptz NOT NULL DEFAULT now()
);
