; Program 4: Sum of multiple numbers
; Adds five numbers from an array using indexed addressing.
;
; Data:   nums = 10, 20, 30, 40, 50 at 0xA0..0xA4
; Result: 150 stored at total (0xA5)
; Cycles: 39
;
; The sum stays below 256, so 8-bit arithmetic gives the correct total.
; Larger totals would wrap around modulo 256 and set the carry flag.

        ORG 0x00
        LDA #0
        STA total      ; total <- 0
        LDX #0         ; index starts at 0
loop:   LDA total
        ADDX nums      ; ACC <- total + nums[X]
        STA total
        INX
        TXA
        CMP #5
        JC  loop       ; repeat while X < 5
        HLT

        ORG 0xA0
nums:   DB 10, 20, 30, 40, 50
total:  DB 0