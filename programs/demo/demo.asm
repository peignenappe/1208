; pointers
.equ ptr_data,          $000
.equ ptr_pixel,         $002
.equ ptr_cursor,        $004

.equ idx_tail,          $010
.equ idx_head,          $012

; variables
.equ sys_key,           $018
.equ sys_item,          $019

.equ snk_direction,     $020
.equ snk_apple_pos,     $021
.equ snk_score,         $022
.equ snk_running,       $023

.equ bcd_hi,            $030
.equ bcd_lo,            $031
.equ bcd_cd,            $032

; strings addresses
.equ str_menu,          $c00
.equ str_play,          $c12
.equ str_info,          $c24
.equ str_shutdown,      $c36
.equ str_score,         $c48
.equ str_paused,        $c5a
.equ str_gameover,      $c6c
.equ str_restart,       $c7e
.equ str_exit,          $c90
.equ str_info_cpu,      $ca2
.equ str_info_ram,      $cc4
.equ str_info_dls,      $d00
.equ str_info_author,   $d22
.equ str_info_rom,      $d44

; data
.equ data_logo,         $e00

; colors
.equ white,             %11111111
.equ blue,              %10000000
.equ cyan,              %11100000
.equ green,             %00110011
.equ red,               %00000110

; keys
.equ key_w,             %00000001
.equ key_a,             %00000010
.equ key_s,             %00000100
.equ key_d,             %00001000
.equ key_q,             %00010000
.equ key_e,             %00100000


; program
.org $800

; initialization
init:
    cli
    cls
    lda #%11000000
    out
    lda #$06
    sta ptr_pixel+1
    jsr logo

    lda #>str_menu
    sta ptr_cursor+1

    lda #0
    sta sys_item
    sta sys_key
    in

menu:
    lda #<str_menu
    sta ptr_cursor
    jsr print
    lda sys_item
    jmp menu_update
menu_loop:
    sei
    cli
    lda sys_key
    jz menu_loop
    psh
    lda #0
    sta sys_key
    pop
    cmp #key_a
    jz menu_left
    cmp #key_d
    jz menu_right
    cmp #key_q
    jz menu_click
    jmp menu_loop
menu_left:
    lda sys_item
    dec
    sta sys_item
    jmp menu_update
menu_right:
    lda sys_item
    inc
    sta sys_item
    jmp menu_update
menu_click:
    ; cli
    lda sys_item
    jz snake
    cmp #1
    jz info
    cmp #2
    jz shutdown
    jmp menu_loop
menu_update:
    jz menu_print_snake
    cmp #1
    jz menu_print_info
    cmp #2
    jz menu_print_shutdown
    lda #0
    sta sys_item
    jmp menu_update
menu_print_snake:
    lda #<str_play
    jmp menu_print
menu_print_info:
    lda #<str_info
    jmp menu_print
menu_print_shutdown:
    lda #<str_shutdown
menu_print:
    sta ptr_cursor
    jsr print
    jmp menu_loop

shutdown:
    lda #%11000000
    out
    cls
    hlt

info:
    lda #<str_info_cpu
    sta ptr_cursor
    jsr print
    lda #24
    jsr long_delay
    lda #<str_info_ram
    sta ptr_cursor
    jsr print
    lda #24
    jsr long_delay

    lda #>str_info_dls ; strings on next page
    sta ptr_cursor+1

    lda #<str_info_dls
    sta ptr_cursor
    jsr print
    lda #24
    jsr long_delay
    lda #<str_info_author
    sta ptr_cursor
    jsr print
    lda #24
    jsr long_delay
    lda #<str_info_rom
    sta ptr_cursor
    jsr print
    lda #24
    jsr long_delay

    lda #>str_info_cpu ; back to first strings page
    sta ptr_cursor+1

    ;in
    jmp menu


snake:
    cls
    lda #$ff
    sta snk_score
    lda #$05
    sta idx_tail+1
    sta idx_head+1
    lda #0
    sta idx_tail
    lda #1
    sta idx_head
    sta snk_direction
    lda #$77
    sta [idx_tail]
    lda #$78
    sta [idx_head]
    lda #$79
    sta snk_apple_pos
    lda #<str_score
    sta ptr_cursor
    jsr print

snake_loop:
    sei
    cli
    lda sys_key
    jz snake_continue
    cmp #key_w
    jz snake_up
    cmp #key_a
    jz snake_left
    cmp #key_s
    jz snake_down
    cmp #key_d
    jz snake_right
    cmp #key_e
    jz snake_pause
snake_continue:
    lda #0
    sta sys_key

    lda [idx_tail] ; load tail address
    sta ptr_pixel ; store tail address in pixel pointer
    lda #0
    sta [ptr_pixel] ; erase pixel
    sta [idx_tail] ; erase tail address in buffer
    inp idx_tail ; increment tail pointer

snake_draw:
    lda [idx_head] ; load head address
    add snk_direction ; add direction 
    inp idx_head ; increment head pointer
    sta [idx_head] ; store new head address
    sta ptr_pixel

    cmp snk_apple_pos ; if new head address equals apple pos
    jz snake_eat

    lda #green
    cmp [ptr_pixel] ; check collision with self
    jz game_over
    sta [ptr_pixel] ; draw new head

    lda #$80
    sub snk_score
    jsr delay

    jmp snake_loop

snake_eat:
    lda #green
    sta [ptr_pixel] ; draw new head
    jsr apple_rnd
    inp snk_score
    lda snk_score
    jsr bcd
    jmp snake_draw

snake_up:
    lda #$10
    sta snk_direction
    jmp snake_continue
snake_left:
    lda #$FF
    sta snk_direction
    jmp snake_continue
snake_down:
    lda #$F0
    sta snk_direction
    jmp snake_continue
snake_right:
    lda #$01
    sta snk_direction
    jmp snake_continue
    
snake_pause:
    lda #0
    sta sys_key
    lda #<str_paused
    sta ptr_cursor
    jsr print
snake_pause_loop:
    sei
    cli
    lda sys_key
    jz snake_pause_loop
    psh
    lda #0
    sta sys_key
    pop
    cmp #key_e
    jz snake_resume
    jmp snake_pause_loop
snake_resume:
    lda #<str_score
    sta ptr_cursor
    jsr print
    lda snk_score
    jsr bcd
    jmp snake_loop

apple_rnd:
    rnd
    sta snk_apple_pos
    sta ptr_pixel
    lda [ptr_pixel]
    jz apple_draw
    jmp apple_rnd
apple_draw:
    lda #red
    sta [ptr_pixel]
    ret

game_over:
    lda #<str_gameover
    sta ptr_cursor
    jsr print
    lda #8
    jsr long_delay
    lda #<str_score
    sta ptr_cursor
    jsr print
    lda snk_score
    jsr bcd
    lda #8
    jsr long_delay
    lda #0
    sta sys_item
    sta sys_key
    in
    jmp gmov_update
gmov_loop:
    sei
    cli
    lda sys_key
    jz gmov_loop
    psh
    lda #0
    sta sys_key
    pop
    cmp #key_a
    jz gmov_left
    cmp #key_d
    jz gmov_right
    cmp #key_q
    jz gmov_click
    jmp gmov_loop
gmov_left:
    lda sys_item
    dec
    sta sys_item
    jmp gmov_update
gmov_right:
    lda sys_item
    inc
    sta sys_item
    jmp gmov_update
gmov_click:
    lda sys_item
    jz snake
    cmp #1
    jz gmov_exit
    jmp gmov_loop
gmov_update:
    jz gmov_print_restart
    cmp #1
    jz gmov_print_exit
    lda #0
    sta sys_item
    jmp gmov_update
gmov_print_restart:
    lda #<str_restart
    jmp gmov_print
gmov_print_exit:
    lda #<str_exit
gmov_print:
    sta ptr_cursor
    jsr print
    jmp gmov_loop
gmov_exit:
    lda #0
    sta sys_item
    jmp menu


long_delay:
    dec
    jz done
    psh
    lda #$80
    jsr delay
    lda sys_key
    jz long_delay_next
    lda #0
    sta sys_key
    pop
    jmp done
long_delay_next:
    pop
    jmp long_delay

delay:
    dec
    jz done
    jmp delay

print:
    lda [ptr_cursor]
    jz done
    out
    inp ptr_cursor
    jmp print

done:
    ret


logo:
    lda #$50
    sta ptr_pixel
    lda #>data_logo
    sta ptr_data+1
    lda #<data_logo
    sta ptr_data
logo_loop:
    lda [ptr_data]
    sta [ptr_pixel]
    inp ptr_pixel
    lda ptr_data
    inc
    cmp #$60
    jz done
    sta ptr_data
    jmp logo_loop


bcd:
    psh
    lda #%10001010
    out
    lda #0
    sta bcd_hi
    sta bcd_lo
    lda #$f8
    sta bcd_cd
    jmp bcd_shift

bcd_loop:
    lda bcd_lo
    and #$0F
    cmp #$05
    jc bcd_units_add3
    jmp bcd_tens_check

bcd_units_add3:
    lda bcd_lo
    add #$03
    sta bcd_lo
bcd_tens_check:
    lda bcd_lo
    and #$F0
    cmp #$50
    jc bcd_tens_add3
    jmp bcd_shift

bcd_tens_add3:
    lda bcd_lo
    add #$30
    sta bcd_lo

bcd_shift:
    clc
    pop
    shl
    psh
    lda bcd_lo
    shl
    sta bcd_lo
    lda bcd_hi
    shl
    and #$0F
    sta bcd_hi
    inp bcd_cd
    lda bcd_cd
    jz bcd_print
    jmp bcd_loop

bcd_print:
    lda bcd_hi
    jz bcd_no_hundreds
    add #$30
    out
    jmp bcd_print_tens

bcd_no_hundreds:
    lda bcd_lo
    ror
    ror
    ror
    ror
    and #$0F
    jz bcd_print_units
    add #$30
    out
    jmp bcd_print_units

bcd_print_tens:
    lda bcd_lo
    ror
    ror
    ror
    ror
    and #$0F
    add #$30
    out
bcd_print_units:
    lda bcd_lo
    and #$0F
    add #$30
    out
    pop
    ret


isr: ; interrupt service routine
    psh
    in
    sta sys_key
    pop
    rti

; strings

.org str_menu
    .byte %11000000, "      MENU      ", 0

.org str_play
    .byte %10010000, "<  Play Snake  >", 0

.org str_info
    .byte %10010000, "<     Info     >", 0

.org str_shutdown
    .byte %10010000, "<   Shutdown   >", 0

.org str_score
    .byte %11000011, "Score: ", 0

.org str_paused
    .byte %11000000, "     Paused     ", 0

.org str_gameover
    .byte %11000000, "   GAME  OVER   ", 0

.org str_restart
    .byte %10010000, "<  Play again  >", 0

.org str_exit
    .byte %10010000, "<     Exit     >", 0

.org str_info_cpu
    .byte %11000000, " 12dx8 COMPUTER ", "  CPU: 1208-D1  ", 0

.org str_info_ram
    .byte %11000000, "   RAM : 2KiB   ", "   ROM : 2KiB   ", 0

.org str_info_dls
    .byte %11000000, "Made in  Digital", "   Logic  Sim   ", 0

.org str_info_author
    .byte %11000000, "Sebastian Lague ", " PeigneNappe9599", 0

.org str_info_rom
    .byte %11000000, "demo.bin   0.2.3", "2026-12-06 21:23", 0

.org data_logo
    .byte blue, blue, blue, cyan, cyan, blue, blue, 0, cyan, cyan, cyan, 0, 0, blue, blue, 0, white, white, white, white, white, white, white, cyan, white, white, white, cyan, blue, white, white, blue, 0, white, 0, white, blue, blue, 0, white, 0, 0, 0, white, white, blue, blue, white, blue, white, 0, 0, white, white, blue, white, 0, 0, 0, white, blue, white, white, blue, white, white, 0, blue, blue, blue, white, white, cyan, cyan, cyan, white, white, blue, blue, white, 0, white, 0, white, white, white, 0, 0, white, white, white, 0, 0, white, white, 0


; interrupt vector

.org $ffe
    jmp isr
