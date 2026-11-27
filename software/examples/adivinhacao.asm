; Aplicacao independente. API: CALL 0008h putc, 0010h getc, 0018h puts.
; Preservar SP, codigo/estado do SO. RET retorna ao comando RUN.
        ORG 0C000h
        LD HL,title
        CALL 0018h
again:
        CALL 0010h
        RET C
        CP 10
        JR Z,again
        CP 13
        JR Z,again
        CALL 0008h
        CP 'Q'
        RET Z
        CP 'q'
        RET Z
        CP '0'
        JR C,invalid
        CP ':'
        JR NC,invalid
        CP '7'
        JR Z,win
        JR C,higher
        LD HL,lower
        JR show
higher:
        LD HL,greater
show:
        CALL 0018h
        JR again
invalid:
        LD HL,bad
        JR show
win:
        LD HL,won
        CALL 0018h
        RET
title: DB "Adivinhe o numero de 0 a 9. Q sai.",13,10,0
lower: DB 13,10,"Menor!",13,10,0
greater: DB 13,10,"Maior!",13,10,0
bad: DB 13,10,"Digite 0 a 9 ou Q.",13,10,0
won: DB 13,10,"Acertou!",13,10,0
