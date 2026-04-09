      *----------------------------------------------------------------*
      * PROGRAM:    REFUND-PROCESS                                    *
      * PURPOSE:    Tax Refund Eligibility Determination              *
      *             Calculates refund amount or balance due for       *
      *             individual taxpayers based on overpayment,        *
      *             withholding, estimated payments, and credits      *
      * SYSTEM:     IRS Integrated Submission & Remittance Processing *
      *             (ISRP) - Refund Disbursement Module              *
      * LANGUAGE:   COBOL-85                                         *
      *----------------------------------------------------------------*
       IDENTIFICATION DIVISION.
       PROGRAM-ID. REFUND-PROCESS.
       AUTHOR. IRS-ISRP-TEAM.
       DATE-WRITTEN. 1995-11-08.

       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SOURCE-COMPUTER. IBM-ES9000.
       OBJECT-COMPUTER. IBM-ES9000.

       DATA DIVISION.
       WORKING-STORAGE SECTION.

      *-- Taxpayer Identity and Filing Status -----------------------
       01  TAXPAYER-SSN         PIC X(9)      VALUE SPACES.
       01  TAX-YEAR             PIC 9(4)      VALUE ZEROS.
       01  FILING-STATUS        PIC X(1)      VALUE SPACES.
           88  SINGLE               VALUE 'S'.
           88  MARRIED-JOINT        VALUE 'M'.
           88  MARRIED-SEPARATE     VALUE 'P'.
           88  HEAD-OF-HOUSEHOLD    VALUE 'H'.

      *-- Tax Liability and Payments --------------------------------
       01  TOTAL-TAX-LIABILITY  PIC 9(9)V99   VALUE ZEROS.
       01  W2-WITHHOLDING       PIC 9(7)V99   VALUE ZEROS.
       01  EST-TAX-PAYMENTS     PIC 9(7)V99   VALUE ZEROS.
       01  TOTAL-PAYMENTS       PIC 9(9)V99   VALUE ZEROS.

      *-- Credits Applied -------------------------------------------
       01  CHILD-TAX-CREDIT     PIC 9(5)V99   VALUE ZEROS.
       01  EDUCATION-CREDIT     PIC 9(5)V99   VALUE ZEROS.
       01  EARNED-INCOME-CREDIT PIC 9(5)V99   VALUE ZEROS.
       01  TOTAL-CREDITS        PIC 9(7)V99   VALUE ZEROS.
       01  ADJUSTED-LIABILITY   PIC 9(9)V99   VALUE ZEROS.

      *-- Prior-Year Balance and Compliance --------------------------
       01  PRIOR-YEAR-BALANCE   PIC S9(7)V99  VALUE ZEROS.
       01  DELINQUENT-RETURNS   PIC 9(2)      VALUE ZEROS.
       01  COMPLIANCE-HOLD-AMT  PIC 9(7)V99   VALUE ZEROS.

      *-- Refund Processing Work Fields -----------------------------
       01  OVERPAYMENT-AMOUNT   PIC 9(9)V99   VALUE ZEROS.
       01  BALANCE-DUE-AMOUNT   PIC 9(9)V99   VALUE ZEROS.
       01  REFUND-AFTER-OFFSET  PIC 9(9)V99   VALUE ZEROS.
       01  FINAL-REFUND-AMOUNT  PIC 9(9)V99   VALUE ZEROS.
       01  PRIOR-BAL-ABS        PIC 9(7)V99   VALUE ZEROS.

      *-- Minimum Refund Threshold ----------------------------------
       01  MIN-REFUND-AMOUNT    PIC 9(5)V99   VALUE 1.00.
       01  MAX-CHECK-AMOUNT     PIC 9(9)V99   VALUE 99999999.99.

      *-- Direct Deposit Information --------------------------------
       01  DIRECT-DEPOSIT-FLAG  PIC X(1)      VALUE 'N'.
           88  DD-REQUESTED         VALUE 'Y'.
           88  CHECK-REQUESTED      VALUE 'N'.
       01  BANK-ROUTING-NUM     PIC X(9)      VALUE SPACES.
       01  BANK-ACCOUNT-NUM     PIC X(17)     VALUE SPACES.
       01  ACCOUNT-TYPE         PIC X(1)      VALUE SPACES.
           88  CHECKING-ACCOUNT     VALUE 'C'.
           88  SAVINGS-ACCOUNT      VALUE 'S'.

      *-- Output Eligibility Fields ---------------------------------
       01  REFUND-ELIGIBLE      PIC X(1)      VALUE 'N'.
           88  IS-ELIGIBLE          VALUE 'Y'.
           88  NOT-ELIGIBLE         VALUE 'N'.
       01  REFUND-STATUS        PIC X(20)     VALUE SPACES.
       01  DISBURSEMENT-METHOD  PIC X(15)     VALUE SPACES.
       01  HOLD-REASON-CODE     PIC X(4)      VALUE SPACES.
       01  WS-RETURN-CODE       PIC 9(2)      VALUE ZEROS.
           88  PROCESS-OK           VALUE 00.
           88  INPUT-ERROR          VALUE 01.

       PROCEDURE DIVISION.

       MAIN-PARA.
           PERFORM VALIDATE-FILING-DATA
           IF INPUT-ERROR
               DISPLAY 'REFUND-PROCESS: Input validation failed for '
                       TAXPAYER-SSN
               STOP RUN
           END-IF
           PERFORM AGGREGATE-PAYMENTS-AND-CREDITS
           PERFORM COMPUTE-OVERPAYMENT-OR-DUE
           PERFORM APPLY-PRIOR-YEAR-OFFSET
           PERFORM CHECK-COMPLIANCE-HOLDS
           PERFORM DETERMINE-DISBURSEMENT-METHOD
           PERFORM DISPLAY-REFUND-RESULT
           STOP RUN.

       VALIDATE-FILING-DATA.
           IF TAXPAYER-SSN = SPACES OR TAXPAYER-SSN = LOW-VALUES
               MOVE 01 TO WS-RETURN-CODE
           END-IF
           IF TOTAL-TAX-LIABILITY < ZEROS
               MOVE 01 TO WS-RETURN-CODE
           END-IF
           IF W2-WITHHOLDING < ZEROS OR EST-TAX-PAYMENTS < ZEROS
               MOVE 01 TO WS-RETURN-CODE
           END-IF.

       AGGREGATE-PAYMENTS-AND-CREDITS.
      *    Sum all tax payments made during the year
           COMPUTE TOTAL-PAYMENTS =
               W2-WITHHOLDING + EST-TAX-PAYMENTS

      *    Aggregate all nonrefundable and refundable credits
           COMPUTE TOTAL-CREDITS =
               CHILD-TAX-CREDIT    +
               EDUCATION-CREDIT    +
               EARNED-INCOME-CREDIT

      *    Apply credits to reduce tax liability (cannot go below 0)
           IF TOTAL-TAX-LIABILITY > TOTAL-CREDITS
               COMPUTE ADJUSTED-LIABILITY =
                   TOTAL-TAX-LIABILITY - TOTAL-CREDITS
           ELSE
               MOVE ZEROS TO ADJUSTED-LIABILITY
           END-IF.

       COMPUTE-OVERPAYMENT-OR-DUE.
      *    Determine if taxpayer overpaid or underpaid
           IF TOTAL-PAYMENTS > ADJUSTED-LIABILITY
               COMPUTE OVERPAYMENT-AMOUNT =
                   TOTAL-PAYMENTS - ADJUSTED-LIABILITY
               MOVE ZEROS TO BALANCE-DUE-AMOUNT
               MOVE 'Y' TO REFUND-ELIGIBLE
           ELSE
               COMPUTE BALANCE-DUE-AMOUNT =
                   ADJUSTED-LIABILITY - TOTAL-PAYMENTS
               MOVE ZEROS TO OVERPAYMENT-AMOUNT
               MOVE 'N' TO REFUND-ELIGIBLE
               MOVE 'BALANCE DUE' TO REFUND-STATUS
           END-IF.

       APPLY-PRIOR-YEAR-OFFSET.
      *    Apply any outstanding prior-year tax debt as offset
      *    PRIOR-YEAR-BALANCE is signed: negative means taxpayer owes
           IF IS-ELIGIBLE AND PRIOR-YEAR-BALANCE < ZEROS
               COMPUTE PRIOR-BAL-ABS = PRIOR-YEAR-BALANCE * -1
               IF OVERPAYMENT-AMOUNT > PRIOR-BAL-ABS
                   COMPUTE REFUND-AFTER-OFFSET =
                       OVERPAYMENT-AMOUNT - PRIOR-BAL-ABS
                   MOVE 'PARTIAL OFFSET' TO REFUND-STATUS
               ELSE
                   MOVE ZEROS TO REFUND-AFTER-OFFSET
                   MOVE 'N'  TO REFUND-ELIGIBLE
                   MOVE 'OFFSET APPLIED' TO REFUND-STATUS
               END-IF
           ELSE
               MOVE OVERPAYMENT-AMOUNT TO REFUND-AFTER-OFFSET
           END-IF.

       CHECK-COMPLIANCE-HOLDS.
      *    Block refund if taxpayer has unfiled prior-year returns
           IF IS-ELIGIBLE AND DELINQUENT-RETURNS > ZEROS
               MOVE 'N'    TO REFUND-ELIGIBLE
               MOVE 'HOLD' TO HOLD-REASON-CODE
               MOVE 'COMPLIANCE HOLD' TO REFUND-STATUS
           END-IF
      *    Check if refund meets minimum disbursement threshold
           IF IS-ELIGIBLE AND
              REFUND-AFTER-OFFSET < MIN-REFUND-AMOUNT
               MOVE 'N'    TO REFUND-ELIGIBLE
               MOVE 'BLTH' TO HOLD-REASON-CODE
               MOVE 'BELOW THRESHOLD' TO REFUND-STATUS
           END-IF
      *    Set final refund amount if still eligible
           IF IS-ELIGIBLE
               MOVE REFUND-AFTER-OFFSET TO FINAL-REFUND-AMOUNT
               MOVE 'APPROVED' TO REFUND-STATUS
           END-IF.

       DETERMINE-DISBURSEMENT-METHOD.
           IF IS-ELIGIBLE
               EVALUATE TRUE
                   WHEN DD-REQUESTED AND
                        BANK-ROUTING-NUM NOT = SPACES AND
                        BANK-ACCOUNT-NUM NOT = SPACES
                       IF CHECKING-ACCOUNT
                           MOVE 'DIRECT DEP-CHK' TO DISBURSEMENT-METHOD
                       ELSE
                           MOVE 'DIRECT DEP-SAV' TO DISBURSEMENT-METHOD
                       END-IF
                   WHEN OTHER
                       MOVE 'PAPER CHECK' TO DISBURSEMENT-METHOD
               END-EVALUATE
           ELSE
               MOVE 'N/A' TO DISBURSEMENT-METHOD
           END-IF.

       DISPLAY-REFUND-RESULT.
           DISPLAY '================================'
           DISPLAY 'REFUND PROCESSING RESULT'
           DISPLAY '================================'
           DISPLAY 'SSN:              ' TAXPAYER-SSN
           DISPLAY 'TAX YEAR:         ' TAX-YEAR
           DISPLAY 'TOTAL PAYMENTS:   ' TOTAL-PAYMENTS
           DISPLAY 'ADJ. LIABILITY:   ' ADJUSTED-LIABILITY
           DISPLAY 'OVERPAYMENT:      ' OVERPAYMENT-AMOUNT
           DISPLAY 'BALANCE DUE:      ' BALANCE-DUE-AMOUNT
           DISPLAY 'FINAL REFUND:     ' FINAL-REFUND-AMOUNT
           DISPLAY 'REFUND ELIGIBLE:  ' REFUND-ELIGIBLE
           DISPLAY 'REFUND STATUS:    ' REFUND-STATUS
           DISPLAY 'DISBURSEMENT:     ' DISBURSEMENT-METHOD
           DISPLAY 'HOLD CODE:        ' HOLD-REASON-CODE.
