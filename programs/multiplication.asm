; Program 2: Multiplication by repeated addition
; Computes result = count x value by adding value to result, count times.
;
; Data:   count = 4 at 0x80,  value = 6 at 0x81
; Result: 24 (0x18) stored at 0x82
; Cycles: 39
;
; Each loop pass decrements count by 1 and adds value once to result.
; The loop ends when count reaches 0 (JZ jumps to done).

        ORG 0x00
start:  LDA count      ; ACC <- count (sets Z if zero)
        JZ  done       ; if count = 0, multiplication is finished
        LDA result
        ADD value      ; result = result + value
        STA result
        LDA count
        SUB #1         ; count = count - 1
        STA count
        JMP start
done:   HLT

        ORG 0x80
count:  DB 4
value:  DB 6
result: DB 0