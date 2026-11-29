"""Versioned public device semantics; no generated computation is implemented."""
INPUT_CONTRACT_VERSION='snapshot-v2'
INPUT_SNAPSHOT_DOC='input_read is a non-consuming snapshot, not a stream: every call copies the same entire message and returns the same byte length. It does not advance a cursor or eventually reach EOF. Read the message once per run. Capacity must fit the complete message.'
