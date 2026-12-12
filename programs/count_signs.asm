; Program 5: Count positive and negative values
; Scans six signed 8-bit values and counts how many are positive and how many are negative.
;
; Data:   0x05 (+5), 0xFD (-3), 0x00 (0), 0x0C (+12), 0xF9 (-7), 0x08 (+8)
; Results: pos = 3 at 0xB6,  neg = 2 at 0xB7
;          (the zero is counted as neither)
; Cycles: 60
;
; LDAX sets N (negative) and Z (zero) from the loaded value.
; JN tests the sign bit, and JZ catches zero before the positive count.

        ORG 0x00
        LDX #0
loop:   LDAX data      ; ACC <- data[X]; sets N and Z
        JN  is_neg     ; N = 1: value is negative
        JZ  next       ; Z = 1: value is zero, count neither
        LDA pos
        ADD #1
        STA pos
        JMP next
is_neg: LDA neg
        ADD #1
        STA neg
next:   INX
        TXA
        CMP #6
        JC  loop       ; repeat while X < 6
        HLT

        ORG 0xB0
data:   DB 0x05, 0xFD, 0x00, 0x0C, 0xF9, 0x08
pos:    DB 0
neg:    DB 0