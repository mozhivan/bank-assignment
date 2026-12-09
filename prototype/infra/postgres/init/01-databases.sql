-- Runs once, when the postgres container starts on an empty volume (plan §9.1, T-002).
-- Creates the four separate stores of NFR-005 and their *_test twins on one server (C-4),
-- the pgvector extension in each, and the two roles the prototype connects as.
--
-- docker-entrypoint runs this file with psql as the superuser, so psql meta-commands work.
-- Role passwords come from the container environment (POSTGRES_APP_* and POSTGRES_JOB_*).

\set ON_ERROR_STOP on

\getenv app_user POSTGRES_APP_USER
\getenv app_password POSTGRES_APP_PASSWORD
\getenv job_user POSTGRES_JOB_USER
\getenv job_password POSTGRES_JOB_PASSWORD

-- app_rw: the backend at runtime. Table grants are added by the migrations (T-005).
-- job_admin: migrations, seeding, refresh and reset. Owns the databases, and may drop and
-- recreate them (reset, FR-105).
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password';
CREATE ROLE :"job_user" LOGIN CREATEDB PASSWORD :'job_password';

-- pgvector needs a superuser to install. Installing it in template1 first means every
-- database created from it has the extension, including the ones reset recreates as job_admin.
\connect template1
CREATE EXTENSION IF NOT EXISTS vector;

\connect postgres
CREATE DATABASE crm OWNER :"job_user";
CREATE DATABASE core_banking OWNER :"job_user";
CREATE DATABASE knowledge OWNER :"job_user";
CREATE DATABASE assistant OWNER :"job_user";
CREATE DATABASE crm_test OWNER :"job_user";
CREATE DATABASE core_banking_test OWNER :"job_user";
CREATE DATABASE knowledge_test OWNER :"job_user";
CREATE DATABASE assistant_test OWNER :"job_user";

-- The app role may connect to the eight stores and nothing else. The owner always can.
REVOKE CONNECT ON DATABASE postgres, crm, core_banking, knowledge, assistant,
    crm_test, core_banking_test, knowledge_test, assistant_test FROM PUBLIC;
GRANT CONNECT ON DATABASE crm, core_banking, knowledge, assistant,
    crm_test, core_banking_test, knowledge_test, assistant_test TO :"app_user";
