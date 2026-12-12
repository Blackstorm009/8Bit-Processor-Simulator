; Program 1: Addition
; Adds two numbers stored in memory and stores the sum.
;
; Data:   a = 5 at 0x80,  b = 3 at 0x81
; Result: 8 stored at 0x82
; Cycles: 4

        ORG 0x00
        LDA a          ; ACC <- M[a]           = 5
        ADD b          ; ACC <- ACC + M[b]     = 8
        STA result     ; M[result] <- ACC      = 8
        HLT

        ORG 0x80
a:      DB 5
b:      DB 3
result: DB 0