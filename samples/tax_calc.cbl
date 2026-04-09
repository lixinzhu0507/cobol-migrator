      *----------------------------------------------------------------*
      * PROGRAM:    TAX-CALC                                          *
      * PURPOSE:    Federal Individual Income Tax Calculation         *
      *             Implements 2023 IRS tax bracket logic             *
      *             for single filers (simplified IRS Schedule X)    *
      * SYSTEM:     IRS Individual Master File (IMF) subsystem       *
      * LANGUAGE:   COBOL-85                                         *
      *----------------------------------------------------------------*
       IDENTIFICATION DIVISION.
       PROGRAM-ID. TAX-CALC.
       AUTHOR. IRS-SYSTEMS-DIVISION.
       DATE-WRITTEN. 1987-03-15.

       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SOURCE-COMPUTER. IBM-3090.
       OBJECT-COMPUTER. IBM-3090.

       DATA DIVISION.
       WORKING-STORAGE SECTION.

      *-- Input Fields -----------------------------------------------
       01  GROSS-INCOME         PIC 9(9)V99   VALUE ZEROS.
       01  FILING-STATUS        PIC X(1)      VALUE SPACES.
           88  SINGLE               VALUE 'S'.
           88  MARRIED-JOINT        VALUE 'M'.
           88  HEAD-OF-HOUSEHOLD    VALUE 'H'.

      *-- Bracket Boundaries (2023 Single Filer) ---------------------
       01  BRACKET-1-LIMIT      PIC 9(9)V99   VALUE 11000.00.
       01  BRACKET-2-LIMIT      PIC 9(9)V99   VALUE 44725.00.
       01  BRACKET-3-LIMIT      PIC 9(9)V99   VALUE 95375.00.
       01  BRACKET-4-LIMIT      PIC 9(9)V99   VALUE 182050.00.
       01  BRACKET-5-LIMIT      PIC 9(9)V99   VALUE 231250.00.
       01  BRACKET-6-LIMIT      PIC 9(9)V99   VALUE 578125.00.

      *-- Tax Rates (stored as percentages, divide by 100 to apply) --
       01  RATE-10              PIC 9(3)V99   VALUE 10.00.
       01  RATE-12              PIC 9(3)V99   VALUE 12.00.
       01  RATE-22              PIC 9(3)V99   VALUE 22.00.
       01  RATE-24              PIC 9(3)V99   VALUE 24.00.
       01  RATE-32              PIC 9(3)V99   VALUE 32.00.
       01  RATE-35              PIC 9(3)V99   VALUE 35.00.
       01  RATE-37              PIC 9(3)V99   VALUE 37.00.

      *-- Base Tax Amounts per Bracket (cumulative floor amounts) -----
       01  BASE-TAX-2           PIC 9(9)V99   VALUE 1100.00.
       01  BASE-TAX-3           PIC 9(9)V99   VALUE 5147.00.
       01  BASE-TAX-4           PIC 9(9)V99   VALUE 16290.00.
       01  BASE-TAX-5           PIC 9(9)V99   VALUE 37104.00.
       01  BASE-TAX-6           PIC 9(9)V99   VALUE 52832.00.
       01  BASE-TAX-7           PIC 9(9)V99   VALUE 174238.25.

      *-- Computation Work Fields ------------------------------------
       01  TAXABLE-INCOME       PIC 9(9)V99   VALUE ZEROS.
       01  BRACKET-INCOME       PIC 9(9)V99   VALUE ZEROS.
       01  MARGINAL-TAX         PIC 9(9)V99   VALUE ZEROS.
       01  TOTAL-TAX-DUE        PIC 9(9)V99   VALUE ZEROS.
       01  EFFECTIVE-RATE       PIC 9(3)V99   VALUE ZEROS.
       01  STANDARD-DEDUCTION   PIC 9(7)V99   VALUE 13850.00.

      *-- Output / Display Fields ------------------------------------
       01  TAX-DUE-DISPLAY      PIC $$$,$$$,$$9.99.
       01  INCOME-DISPLAY       PIC $$$,$$$,$$9.99.
       01  RATE-DISPLAY         PIC ZZ9.99.
       01  WS-RETURN-CODE       PIC 9(2)       VALUE ZEROS.
           88  SUCCESS              VALUE 00.
           88  INVALID-INPUT        VALUE 01.

       PROCEDURE DIVISION.

       MAIN-PARA.
           PERFORM VALIDATE-INPUT
           IF INVALID-INPUT
               DISPLAY 'ERROR: Invalid income or filing status'
               STOP RUN
           END-IF
           PERFORM APPLY-STANDARD-DEDUCTION
           PERFORM CALCULATE-TAX-BRACKET
           PERFORM COMPUTE-EFFECTIVE-RATE
           PERFORM DISPLAY-RESULTS
           STOP RUN.

       VALIDATE-INPUT.
           IF GROSS-INCOME <= ZEROS
               MOVE 01 TO WS-RETURN-CODE
           END-IF
           IF FILING-STATUS NOT = 'S' AND
              FILING-STATUS NOT = 'M' AND
              FILING-STATUS NOT = 'H'
               MOVE 01 TO WS-RETURN-CODE
           END-IF.

       APPLY-STANDARD-DEDUCTION.
           IF GROSS-INCOME > STANDARD-DEDUCTION
               COMPUTE TAXABLE-INCOME =
                   GROSS-INCOME - STANDARD-DEDUCTION
           ELSE
               MOVE ZEROS TO TAXABLE-INCOME
           END-IF.

       CALCULATE-TAX-BRACKET.
           EVALUATE TRUE
               WHEN TAXABLE-INCOME <= BRACKET-1-LIMIT
                   COMPUTE TOTAL-TAX-DUE =
                       TAXABLE-INCOME * RATE-10 / 100

               WHEN TAXABLE-INCOME <= BRACKET-2-LIMIT
                   COMPUTE BRACKET-INCOME =
                       TAXABLE-INCOME - BRACKET-1-LIMIT
                   COMPUTE MARGINAL-TAX =
                       BRACKET-INCOME * RATE-12 / 100
                   COMPUTE TOTAL-TAX-DUE =
                       BASE-TAX-2 + MARGINAL-TAX

               WHEN TAXABLE-INCOME <= BRACKET-3-LIMIT
                   COMPUTE BRACKET-INCOME =
                       TAXABLE-INCOME - BRACKET-2-LIMIT
                   COMPUTE MARGINAL-TAX =
                       BRACKET-INCOME * RATE-22 / 100
                   COMPUTE TOTAL-TAX-DUE =
                       BASE-TAX-3 + MARGINAL-TAX

               WHEN TAXABLE-INCOME <= BRACKET-4-LIMIT
                   COMPUTE BRACKET-INCOME =
                       TAXABLE-INCOME - BRACKET-3-LIMIT
                   COMPUTE MARGINAL-TAX =
                       BRACKET-INCOME * RATE-24 / 100
                   COMPUTE TOTAL-TAX-DUE =
                       BASE-TAX-4 + MARGINAL-TAX

               WHEN TAXABLE-INCOME <= BRACKET-5-LIMIT
                   COMPUTE BRACKET-INCOME =
                       TAXABLE-INCOME - BRACKET-4-LIMIT
                   COMPUTE MARGINAL-TAX =
                       BRACKET-INCOME * RATE-32 / 100
                   COMPUTE TOTAL-TAX-DUE =
                       BASE-TAX-5 + MARGINAL-TAX

               WHEN TAXABLE-INCOME <= BRACKET-6-LIMIT
                   COMPUTE BRACKET-INCOME =
                       TAXABLE-INCOME - BRACKET-5-LIMIT
                   COMPUTE MARGINAL-TAX =
                       BRACKET-INCOME * RATE-35 / 100
                   COMPUTE TOTAL-TAX-DUE =
                       BASE-TAX-6 + MARGINAL-TAX

               WHEN OTHER
                   COMPUTE BRACKET-INCOME =
                       TAXABLE-INCOME - BRACKET-6-LIMIT
                   COMPUTE MARGINAL-TAX =
                       BRACKET-INCOME * RATE-37 / 100
                   COMPUTE TOTAL-TAX-DUE =
                       BASE-TAX-7 + MARGINAL-TAX
           END-EVALUATE.

       COMPUTE-EFFECTIVE-RATE.
           IF GROSS-INCOME > ZEROS
               COMPUTE EFFECTIVE-RATE =
                   TOTAL-TAX-DUE / GROSS-INCOME * 100
           ELSE
               MOVE ZEROS TO EFFECTIVE-RATE
           END-IF.

       DISPLAY-RESULTS.
           MOVE GROSS-INCOME    TO INCOME-DISPLAY
           MOVE TOTAL-TAX-DUE   TO TAX-DUE-DISPLAY
           MOVE EFFECTIVE-RATE  TO RATE-DISPLAY
           DISPLAY '================================'
           DISPLAY 'IRS TAX CALCULATION RESULT'
           DISPLAY '================================'
           DISPLAY 'GROSS INCOME:    ' INCOME-DISPLAY
           DISPLAY 'TAXABLE INCOME:  ' TAXABLE-INCOME
           DISPLAY 'TOTAL TAX DUE:   ' TAX-DUE-DISPLAY
           DISPLAY 'EFFECTIVE RATE:  ' RATE-DISPLAY '%'.
