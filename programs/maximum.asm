; Program 3: Maximum value in an array
; Scans a 5-element array with indexed addressing and keeps the largest value.
;
; Data:   array = 12, 45, 7, 99, 23 at 0x90..0x94
; Result: 99 stored at maxv (0x95)
; Cycles: 35
;
; Method: maxv starts as array[0]. For each later element, CMP sets C = 1
; when the element is smaller than maxv; JC then skips the update.
; X is the index, and TXA copies it to ACC so CMP #5 can end the loop.

        ORG 0x00
        LDX #0
        LDAX array     ; ACC <- array[0]
        STA maxv       ; maxv <- array[0]
        LDX #1         ; start scanning at element 1
loop:   LDAX array     ; ACC <- array[X]
        CMP maxv       ; flags from array[X] - maxv
        JC  next       ; C = 1 means array[X] < maxv: keep current max
        STA maxv       ; array[X] is the new maximum
next:   INX
        TXA            ; ACC <- X, so CMP can test the index
        CMP #5         ; C = 1 while X < 5
        JC  loop
        HLT

        ORG 0x90
array:  DB 12, 45, 7, 99, 23
maxv:   DB 0