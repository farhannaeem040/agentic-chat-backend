-- Creates two read only SQL Server logins for testing roles, on a developer's own computer only.
--   cxi_test_admin: role "admin", reads CXI_SEM and CXI_PDM (not the card number table)
--   cxi_test_user:  role "user", reads only the ATM estate data, no transactions
-- For a real server use create_cxi_admin_login.sql, with a strong password.
--
-- Type a test password between the quotes, run it once in SSMS, and close the file WITHOUT saving it.
-- It only adds logins and permissions. It changes no table and no data.

DECLARE @password nvarchar(128) = N'';  -- type it here, for this run only

SET NOCOUNT ON;
SET XACT_ABORT ON;  -- any error undoes everything

IF LEN(@password) = 0
    THROW 50001, 'Type a password at the top of the script. Nothing was changed.', 1;

IF SUSER_ID(N'cxi_test_admin') IS NOT NULL OR SUSER_ID(N'cxi_test_user') IS NOT NULL
    THROW 50002, 'A test login already exists. Nothing was changed.', 1;

BEGIN TRANSACTION;

-- CREATE LOGIN does not accept a variable, so each statement is built as text. QUOTENAME makes the password safe.
DECLARE @options nvarchar(max) =
    N' WITH PASSWORD = ' + QUOTENAME(@password, '''') + N', DEFAULT_DATABASE = CXI_SEM, CHECK_POLICY = ON;';
DECLARE @create_admin nvarchar(max) = N'CREATE LOGIN cxi_test_admin' + @options;
DECLARE @create_user nvarchar(max) = N'CREATE LOGIN cxi_test_user' + @options;
EXEC (@create_admin);
EXEC (@create_user);

USE CXI_SEM;
CREATE USER cxi_test_admin FOR LOGIN cxi_test_admin;
ALTER ROLE db_datareader ADD MEMBER cxi_test_admin;  -- db_datareader = may read, may not change anything
CREATE USER cxi_test_user FOR LOGIN cxi_test_user;
GRANT SELECT ON rpt.VW_ATM_ESTATE_AGGR TO cxi_test_user;
GRANT SELECT ON rpt.VW_UT01_ATM_ESTATE_CHURN TO cxi_test_user;
GRANT SELECT ON rpt.VW_UT01_ATM_CATCHMENT_AGGR TO cxi_test_user;
GRANT SELECT ON rpt.VW_UT01_ATM_AGE_INSTANCE_MONTH TO cxi_test_user;
GRANT SELECT ON rpt.VW_FLTR_CITY TO cxi_test_user;
GRANT SELECT ON rpt.VW_FLTR_REGION TO cxi_test_user;
GRANT SELECT ON rpt.VW_FLTR_AS_AT_MONTH TO cxi_test_user;

USE CXI_PDM;
CREATE USER cxi_test_admin FOR LOGIN cxi_test_admin;
ALTER ROLE db_datareader ADD MEMBER cxi_test_admin;
DENY SELECT ON dbo.BNK_CARD_BIN TO cxi_test_admin;  -- card number prefixes; no reporting view needs them
CREATE USER cxi_test_user FOR LOGIN cxi_test_user;
-- The estate views above read these tables, so the login needs them too. None of them holds transactions.
GRANT SELECT ON dbo.ATM_CHNL TO cxi_test_user;
GRANT SELECT ON dbo.ATM_CHNL_INST TO cxi_test_user;
GRANT SELECT ON dbo.ATM_CHNL_MODL_TYPE TO cxi_test_user;
GRANT SELECT ON dbo.ATM_CHNL_OS_TYPE TO cxi_test_user;
GRANT SELECT ON dbo.ATM_FUNC_TYPE TO cxi_test_user;
GRANT SELECT ON dbo.ATM_PLACEMT_TYPE TO cxi_test_user;
GRANT SELECT ON dbo.ATM_VNDR TO cxi_test_user;
GRANT SELECT ON dbo.CHNL TO cxi_test_user;
GRANT SELECT ON dbo.CHNL_LOC TO cxi_test_user;
GRANT SELECT ON dbo.CITY TO cxi_test_user;
GRANT SELECT ON dbo.CTRY TO cxi_test_user;
GRANT SELECT ON dbo.DSTRCT TO cxi_test_user;
GRANT SELECT ON dbo.LOC_TYPE TO cxi_test_user;
GRANT SELECT ON dbo.LOCATION TO cxi_test_user;
GRANT SELECT ON dbo.NTWK_CNCTVT_TYPE TO cxi_test_user;

COMMIT;
PRINT 'Created cxi_test_admin and cxi_test_user.';

-- To remove them again, run:
--   USE CXI_SEM; DROP USER cxi_test_admin; DROP USER cxi_test_user;
--   USE CXI_PDM; DROP USER cxi_test_admin; DROP USER cxi_test_user;
--   DROP LOGIN cxi_test_admin; DROP LOGIN cxi_test_user;
