-- Creates the read only SQL Server login that the app uses for the role "admin" (feature 4c).
-- Run it once in SSMS, with your own Windows login, on the server that holds CXI_SEM and CXI_PDM.
--
-- 1. Type a strong password between the quotes below.
-- 2. Press F5. The last result should show: can_read_sem 1, can_read_pdm 1, and 0 in the other columns.
-- 3. Keep the password in a password manager. Close this file WITHOUT saving it.
--
-- It only adds a login and its permissions. It changes no table and no data.

DECLARE @password nvarchar(128) = N'';  -- type it here, for this run only

SET NOCOUNT ON;
SET XACT_ABORT ON;  -- any error undoes everything

IF LEN(@password) < 12
    THROW 50001, 'Type a password of at least 12 characters at the top of the script. Nothing was changed.', 1;

IF SUSER_ID(N'cxi_chat_admin') IS NOT NULL
    THROW 50002, 'The login cxi_chat_admin already exists. Nothing was changed.', 1;

BEGIN TRANSACTION;

-- CREATE LOGIN does not accept a variable, so the statement is built as text. QUOTENAME makes the password safe.
DECLARE @create nvarchar(max) =
    N'CREATE LOGIN cxi_chat_admin WITH PASSWORD = ' + QUOTENAME(@password, '''')
    + N', DEFAULT_DATABASE = CXI_SEM, CHECK_POLICY = ON;';
EXEC (@create);

-- The reporting views in CXI_SEM read tables in CXI_PDM, so the login needs to read both databases.
USE CXI_SEM;
CREATE USER cxi_chat_admin FOR LOGIN cxi_chat_admin;
ALTER ROLE db_datareader ADD MEMBER cxi_chat_admin;  -- db_datareader = may read, may not change anything

USE CXI_PDM;
CREATE USER cxi_chat_admin FOR LOGIN cxi_chat_admin;
ALTER ROLE db_datareader ADD MEMBER cxi_chat_admin;
DENY SELECT ON dbo.BNK_CARD_BIN TO cxi_chat_admin;  -- card number prefixes; no reporting view needs them

COMMIT;

-- Check the result as the new login.
EXECUTE AS LOGIN = 'cxi_chat_admin';
SELECT
    HAS_PERMS_BY_NAME('CXI_SEM.rpt.VW_ATM_ESTATE_AGGR', 'OBJECT', 'SELECT') AS can_read_sem,
    HAS_PERMS_BY_NAME('CXI_PDM.agg.ATM_DLY_AGG', 'OBJECT', 'SELECT') AS can_read_pdm,
    HAS_PERMS_BY_NAME('CXI_SEM.rpt.ATM_ESTATE_AGGR', 'OBJECT', 'UPDATE') AS can_change_sem,
    HAS_PERMS_BY_NAME('CXI_PDM.agg.ATM_DLY_AGG', 'OBJECT', 'UPDATE') AS can_change_pdm,
    HAS_PERMS_BY_NAME('CXI_PDM.dbo.BNK_CARD_BIN', 'OBJECT', 'SELECT') AS can_read_card_numbers,
    HAS_DBACCESS('CXI_KEYS') AS can_open_keys,
    HAS_DBACCESS('CXI_STG') AS can_open_staging;
REVERT;
