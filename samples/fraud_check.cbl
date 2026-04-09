      *----------------------------------------------------------------*
      * PROGRAM:    FRAUD-CHECK                                       *
      * PURPOSE:    Tax Return Fraud Detection Rule Engine            *
      *             Evaluates refund claims for anomaly indicators    *
      *             based on IRS Automated Underreporter (AUR) rules  *
      * SYSTEM:     IRS Compliance Data Warehouse                    *
      * LANGUAGE:   COBOL-85                                         *
      *----------------------------------------------------------------*
       IDENTIFICATION DIVISION.
       PROGRAM-ID. FRAUD-CHECK.
       AUTHOR. IRS-COMPLIANCE-UNIT.
       DATE-WRITTEN. 1993-06-20.

       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SOURCE-COMPUTER. IBM-ES9000.
       OBJECT-COMPUTER. IBM-ES9000.

       DATA DIVISION.
       WORKING-STORAGE SECTION.

      *-- Taxpayer Identification ------------------------------------
       01  TAXPAYER-ID          PIC X(9)      VALUE SPACES.
       01  TAX-YEAR             PIC 9(4)      VALUE ZEROS.

      *-- Reported Income Fields ------------------------------------
       01  REPORTED-WAGES       PIC 9(9)V99   VALUE ZEROS.
       01  REPORTED-INTEREST    PIC 9(7)V99   VALUE ZEROS.
       01  REPORTED-DIVIDENDS   PIC 9(7)V99   VALUE ZEROS.
       01  REPORTED-OTHER-INC   PIC 9(7)V99   VALUE ZEROS.
       01  TOTAL-REPORTED-INC   PIC 9(9)V99   VALUE ZEROS.

      *-- Third-Party Verified Amounts (from W-2, 1099, etc.) -------
       01  VERIFIED-WAGES       PIC 9(9)V99   VALUE ZEROS.
       01  VERIFIED-INTEREST    PIC 9(7)V99   VALUE ZEROS.
       01  VERIFIED-DIVIDENDS   PIC 9(7)V99   VALUE ZEROS.

      *-- Refund and Credit Fields ----------------------------------
       01  CLAIMED-REFUND       PIC 9(7)V99   VALUE ZEROS.
       01  CLAIMED-EITC         PIC 9(5)V99   VALUE ZEROS.
       01  CLAIMED-CHILD-CREDIT PIC 9(5)V99   VALUE ZEROS.
       01  CLAIMED-WITHHOLDING  PIC 9(7)V99   VALUE ZEROS.

      *-- Fraud Detection Thresholds --------------------------------
       01  HIGH-REFUND-LIMIT    PIC 9(7)V99   VALUE 10000.00.
       01  INCOME-DISCREPANCY   PIC 9(7)V99   VALUE ZEROS.
       01  DISCREPANCY-LIMIT    PIC 9(7)V99   VALUE 500.00.
       01  MAX-EITC-INCOME      PIC 9(7)V99   VALUE 56838.00.
       01  MAX-EITC-AMOUNT      PIC 9(5)V99   VALUE 7430.00.
       01  WITHHOLD-RATIO-LIMIT PIC 9(3)V99   VALUE 40.00.
       01  WITHHOLD-RATIO       PIC 9(3)V99   VALUE ZEROS.

      *-- Risk Scoring Work Fields ----------------------------------
       01  RISK-SCORE           PIC 9(3)      VALUE ZEROS.
       01  RISK-INCREMENT       PIC 9(3)      VALUE ZEROS.

      *-- Output Flags and Results ----------------------------------
       01  FRAUD-FLAG           PIC X(1)      VALUE 'N'.
           88  FRAUD-DETECTED       VALUE 'Y'.
           88  NO-FRAUD             VALUE 'N'.
       01  REVIEW-FLAG          PIC X(1)      VALUE 'N'.
           88  MANUAL-REVIEW        VALUE 'Y'.
       01  RISK-LEVEL           PIC X(10)     VALUE SPACES.
       01  FRAUD-REASON-CODE    PIC X(4)      VALUE SPACES.

      *-- Work Fields -----------------------------------------------
       01  WS-TEMP              PIC 9(9)V99   VALUE ZEROS.
       01  WS-RETURN-CODE       PIC 9(2)      VALUE ZEROS.
           88  PROCESS-OK           VALUE 00.
           88  DATA-ERROR           VALUE 01.

       PROCEDURE DIVISION.

       MAIN-PARA.
           PERFORM VALIDATE-INPUT-DATA
           IF DATA-ERROR
               DISPLAY 'FRAUD-CHECK: Invalid input data for '
                       TAXPAYER-ID
               STOP RUN
           END-IF
           PERFORM COMPUTE-TOTAL-INCOME
           PERFORM CHECK-INCOME-DISCREPANCY
           PERFORM CHECK-REFUND-AMOUNT
           PERFORM CHECK-EITC-ELIGIBILITY
           PERFORM CHECK-WITHHOLDING-RATIO
           PERFORM EVALUATE-RISK-LEVEL
           PERFORM DISPLAY-FRAUD-RESULT
           STOP RUN.

       VALIDATE-INPUT-DATA.
           IF TAXPAYER-ID = SPACES OR TAXPAYER-ID = LOW-VALUES
               MOVE 01 TO WS-RETURN-CODE
           END-IF
           IF TAX-YEAR < 2000 OR TAX-YEAR > 2099
               MOVE 01 TO WS-RETURN-CODE
           END-IF.

       COMPUTE-TOTAL-INCOME.
           COMPUTE TOTAL-REPORTED-INC =
               REPORTED-WAGES    +
               REPORTED-INTEREST +
               REPORTED-DIVIDENDS +
               REPORTED-OTHER-INC.

       CHECK-INCOME-DISCREPANCY.
      *    Compare taxpayer-reported wages to IRS-verified W-2 data
           COMPUTE INCOME-DISCREPANCY =
               VERIFIED-WAGES - REPORTED-WAGES
           IF INCOME-DISCREPANCY < ZEROS
               COMPUTE INCOME-DISCREPANCY = INCOME-DISCREPANCY * -1
           END-IF
           IF INCOME-DISCREPANCY > DISCREPANCY-LIMIT
               ADD 30 TO RISK-SCORE
               MOVE 'IC01' TO FRAUD-REASON-CODE
           END-IF
      *    Check interest and dividend discrepancies
           COMPUTE WS-TEMP =
               VERIFIED-INTEREST - REPORTED-INTEREST
           IF WS-TEMP < ZEROS
               COMPUTE WS-TEMP = WS-TEMP * -1
           END-IF
           IF WS-TEMP > DISCREPANCY-LIMIT
               ADD 20 TO RISK-SCORE
           END-IF.

       CHECK-REFUND-AMOUNT.
      *    Flag unusually large refund claims for manual review
           IF CLAIMED-REFUND > HIGH-REFUND-LIMIT
               ADD 25 TO RISK-SCORE
               MOVE 'Y'    TO REVIEW-FLAG
               MOVE 'RF01' TO FRAUD-REASON-CODE
           END-IF
      *    Withholding cannot exceed reported wages
           IF CLAIMED-WITHHOLDING > REPORTED-WAGES
               ADD 40 TO RISK-SCORE
               MOVE 'WH01' TO FRAUD-REASON-CODE
           END-IF.

       CHECK-EITC-ELIGIBILITY.
      *    Verify EITC claim is within allowable limits
           IF CLAIMED-EITC > ZEROS
               IF TOTAL-REPORTED-INC > MAX-EITC-INCOME
                   ADD 50 TO RISK-SCORE
                   MOVE 'EC01' TO FRAUD-REASON-CODE
               END-IF
               IF CLAIMED-EITC > MAX-EITC-AMOUNT
                   ADD 35 TO RISK-SCORE
                   MOVE 'EC02' TO FRAUD-REASON-CODE
               END-IF
           END-IF.

       CHECK-WITHHOLDING-RATIO.
      *    Withholding-to-income ratio should not exceed 40%
           IF TOTAL-REPORTED-INC > ZEROS
               COMPUTE WITHHOLD-RATIO =
                   CLAIMED-WITHHOLDING / TOTAL-REPORTED-INC * 100
               IF WITHHOLD-RATIO > WITHHOLD-RATIO-LIMIT
                   ADD 20 TO RISK-SCORE
               END-IF
           END-IF.

       EVALUATE-RISK-LEVEL.
           EVALUATE TRUE
               WHEN RISK-SCORE >= 80
                   MOVE 'Y'        TO FRAUD-FLAG
                   MOVE 'Y'        TO REVIEW-FLAG
                   MOVE 'HIGH-RISK' TO RISK-LEVEL
               WHEN RISK-SCORE >= 50
                   MOVE 'Y'        TO REVIEW-FLAG
                   MOVE 'MED-RISK'  TO RISK-LEVEL
               WHEN RISK-SCORE >= 20
                   MOVE 'REVIEW'    TO RISK-LEVEL
               WHEN OTHER
                   MOVE 'LOW-RISK'  TO RISK-LEVEL
           END-EVALUATE.

       DISPLAY-FRAUD-RESULT.
           DISPLAY '================================'
           DISPLAY 'FRAUD DETECTION RESULT'
           DISPLAY '================================'
           DISPLAY 'TAXPAYER ID:   ' TAXPAYER-ID
           DISPLAY 'RISK SCORE:    ' RISK-SCORE
           DISPLAY 'RISK LEVEL:    ' RISK-LEVEL
           DISPLAY 'FRAUD FLAG:    ' FRAUD-FLAG
           DISPLAY 'REVIEW FLAG:   ' REVIEW-FLAG
           DISPLAY 'REASON CODE:   ' FRAUD-REASON-CODE.
