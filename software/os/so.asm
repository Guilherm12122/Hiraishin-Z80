; Hiraishin SO v0.1. Sem interrupcoes. Estado F000h, linha F100h, staging F200h.
; Carga Intel HEX: dados contiguos de C000h a EFFFh, ate 16 bytes por registro.
; Somente tipos 00 e 01. '+' confirma registro. EOF libera RUN.
        ORG 8000h
        JP start
        JP putc
        JP getc
        JP puts
start:
        XOR A
        LD (0F000h),A  ; aplicacao valida
        LD HL,welcome
        CALL puts
main:
        LD SP,0FFFEh
        LD HL,prompt
        CALL puts
        LD HL,0F100h
        LD B,0
line:
        CALL getc
        JP C,io_error
        CP 10
        JR Z,line
        CP 13
        JR Z,line_end
        CP 'a'
        JR C,upper_done
        CP 123
        JR NC,upper_done
        SUB 32
upper_done:
        LD C,A
        LD A,B
        CP 15
        JR NC,line
        LD A,C
        LD (HL),A
        INC HL
        INC B
        CALL putc
        JP C,io_error
        JR line
line_end:
        LD (HL),0
        CALL newline
        LD HL,0F100h
        LD DE,cmd_help
        CALL equals
        JP Z,help
        LD HL,0F100h
        LD DE,cmd_load
        CALL equals
        JP Z,load
        LD HL,0F100h
        LD DE,cmd_run
        CALL equals
        JP Z,run
        LD A,(0F100h)
        OR A
        JP Z,main
        LD HL,unknown
        CALL puts
        JP main
help:
        LD HL,help_text
        CALL puts
        JP main
run:
        LD A,(0F000h)
        OR A
        JR Z,no_app
        CALL 0C000h
        ; Aplicacao deve restaurar SP e preservar memoria do SO.
        LD HL,returned
        CALL puts
        JP main
no_app:
        LD HL,no_app_text
        CALL puts
        JP main
io_error:
        XOR A
        OUT (01h),A
        LD HL,io_error_text
        CALL puts
        JP main

; Comparar string HL e DE. Preserva Z=1 somente se iguais.
equals:
        LD A,(DE)
        CP (HL)
        RET NZ
        OR A
        RET Z
        INC HL
        INC DE
        JR equals

load:
        XOR A
        LD (0F000h),A
        LD HL,0C000h
        LD (0F002h),HL ; proximo endereco esperado
        LD HL,load_text
        CALL puts
record:
        CALL getc
        JP C,load_error
        CP 13
        JR Z,record
        CP 10
        JR Z,record
        CP ':'
        JP NZ,load_error
        LD E,0          ; soma do registro
        CALL hex_byte
        JP C,load_error
        CP 17
        JP NC,load_error
        LD (0F005h),A  ; comprimento
        CALL hex_byte
        JP C,load_error
        LD H,A
        CALL hex_byte
        JP C,load_error
        LD L,A
        LD (0F006h),HL ; endereco do registro
        CALL hex_byte
        JP C,load_error
        LD (0F008h),A  ; tipo
        OR A
        JP NZ,eof
        ; Dados: exigir comprimento >0 e endereco contiguo em C000h..EFFFh.
        LD A,(0F005h)
        OR A
        JP Z,load_error
        LD A,H
        CP 0C0h
        JP C,load_error
        CP 0F0h
        JP NC,load_error
        LD BC,(0F002h)
        LD A,H
        CP B
        JP NZ,load_error
        LD A,L
        CP C
        JP NZ,load_error
        LD A,(0F005h)
        LD B,A
        LD HL,0F200h
data_loop:
        CALL hex_byte
        JP C,load_error
        LD (HL),A
        INC HL
        DJNZ data_loop
        CALL hex_byte
        JP C,load_error
        LD A,E
        OR A
        JP NZ,load_error
        ; Verificar fim da faixa antes de escrever qualquer byte na aplicacao.
        LD HL,(0F006h)
        LD A,(0F005h)
        LD B,A
range_loop:
        LD A,H
        CP 0F0h
        JP NC,load_error
        INC HL
        DJNZ range_loop
        LD (0F002h),HL
        LD DE,(0F006h)
        LD HL,0F200h
        LD A,(0F005h)
        LD C,A
        LD B,0
        LDIR
        LD A,'+'
        CALL putc
        JP C,load_error
        JP record
eof:
        CP 1
        JP NZ,load_error
        LD A,(0F005h)
        OR A
        JP NZ,load_error
        LD A,H
        OR L
        JP NZ,load_error
        CALL hex_byte
        JP C,load_error
        LD A,E
        OR A
        JP NZ,load_error
        LD HL,(0F002h)
        LD A,H
        CP 0C0h
        JR NZ,eof_ok
        LD A,L
        OR A
        JP Z,load_error
eof_ok:
        LD A,1
        LD (0F000h),A
        LD HL,load_ok
        CALL puts
        JP main
load_error:
        XOR A
        LD (0F000h),A
        LD HL,load_bad
        CALL puts
        ; Descartar o restante da linha para evitar executa-lo como comando.
drain:
        CALL getc
        JR C,drain_done
        CP 10
        JR Z,drain_done
        CP 13
        JR NZ,drain
drain_done:
        JP main

; Le dois hexadecimais. E acumula checksum. Preserva B,C,D,H,L.
hex_byte:
        PUSH BC
        CALL nibble
        JR C,hex_done
        RLCA
        RLCA
        RLCA
        RLCA
        LD C,A
        CALL nibble
        JR C,hex_done
        OR C
        LD C,A
        ADD A,E
        LD E,A
        LD A,C
        OR A
hex_done:
        POP BC
        RET
nibble:
        CALL getc
        RET C
        CP '0'
        JR C,bad_nibble
        CP ':'
        JR C,digit
        AND 0DFh
        CP 'A'
        JR C,bad_nibble
        CP 'G'
        JR NC,bad_nibble
        SUB 55
        OR A
        RET
digit:
        SUB '0'
        OR A
        RET
bad_nibble:
        SCF
        RET

puts:
        LD A,(HL)
        OR A
        RET Z
        CALL putc
        RET C
        INC HL
        JR puts
newline:
        LD A,13
        CALL putc
        LD A,10
        JP putc

; PUTCHAR preserva AF (exceto flags), BC, DE, HL. Limites por contagem.
putc:
        PUSH BC
        PUSH AF
        LD C,A
        LD BC,20480
tx_idle:
        IN A,(01h)
        AND 1
        JR Z,tx_begin
        DEC BC
        LD A,B
        OR C
        JR NZ,tx_idle
        JP tx_fail
tx_begin:
        POP AF
        PUSH AF
        OUT (00h),A
        LD A,1
        OUT (01h),A
        LD BC,20480
tx_ack:
        IN A,(01h)
        AND 1
        JR NZ,tx_drop
        DEC BC
        LD A,B
        OR C
        JR NZ,tx_ack
        JP tx_fail
tx_drop:
        XOR A
        OUT (01h),A
        CALL wait_low
        JR C,tx_fail
        POP AF
        POP BC
        OR A
        RET
tx_fail:
        XOR A
        OUT (01h),A
        POP AF
        POP BC
        SCF
        RET

; GETCHAR preserva BC, DE, HL. Timeout tambem permite abandonar carga interrompida.
getc:
        PUSH BC
        LD A,2
        OUT (01h),A
        CALL wait_low
        JR C,rx_fail
        LD A,3
        OUT (01h),A
        LD BC,20480
rx_ack:
        IN A,(01h)
        AND 1
        JR NZ,rx_read
        DEC BC
        LD A,B
        OR C
        JR NZ,rx_ack
        JR rx_fail
rx_read:
        IN A,(00h)
        PUSH AF
        LD A,2
        OUT (01h),A
        CALL wait_low
        JR C,rx_fail_saved
        XOR A
        OUT (01h),A
        POP AF
        POP BC
        OR A
        RET
rx_fail_saved:
        POP AF
rx_fail:
        XOR A
        OUT (01h),A
        POP BC
        SCF
        RET
wait_low:
        LD BC,20480
low_poll:
        IN A,(01h)
        AND 1
        RET Z
        DEC BC
        LD A,B
        OR C
        JR NZ,low_poll
        SCF
        RET

welcome: DB "HIRAISHIN SO 0.1",13,10,"HELP LOAD RUN",13,10,0
prompt: DB "H> ",0
cmd_help: DB "HELP",0
cmd_load: DB "LOAD",0
cmd_run: DB "RUN",0
help_text: DB "LOAD: Intel HEX em C000h. RUN: executar. Reset: reiniciar.",13,10,0
unknown: DB "Comando desconhecido",13,10,0
no_app_text: DB "Sem aplicacao valida. Use LOAD.",13,10,0
load_text: DB "Envie Intel HEX, ate 16 bytes por linha. Espere +.",13,10,0
load_ok: DB 13,10,"LOAD OK",13,10,0
load_bad: DB 13,10,"LOAD ERRO",13,10,0
returned: DB 13,10,"Retorno ao SO",13,10,0
io_error_text: DB 13,10,"Timeout serial",13,10,0
