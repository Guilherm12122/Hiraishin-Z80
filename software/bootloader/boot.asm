; ROM: vetores de servico publicos. SO montado para 8000h e armazenado em 4000h.
        ORG 0000h
        JP boot
        ORG 0008h
        JP 8003h       ; PUTCHAR: A=caractere, carry=erro
        ORG 0010h
        JP 8006h       ; GETCHAR: A=caractere, carry=timeout
        ORG 0018h
        JP 8009h       ; PUTS: HL=string terminada em zero
        ORG 0100h
boot:
        DI
        LD SP,0FFFEh
        XOR A
        OUT (01h),A
        LD B,64
boot_delay:
        DJNZ boot_delay
        LD HL,4000h
        LD DE,8000h
        LD BC,SO_SIZE  ; tamanho ligado pelo gerador, sem copiar espaco vazio
        LDIR
        JP 8000h
