"""Чоловічі портрет і постать трьох тем (#7493, крок 8) → шість SVG у поточну теку. У кахлі низ портрета (шарф і пальто) —
з жіночого малюнка: `kahlia-portret-ж.png`, той самий `kahlia-portret.webp` у PNG. На сторінку йдуть WebP висотою 400 і 468."""
import base64
Б='#4A2718'; К='#FBEBD6'
def р(ф): return 'data:image/png;base64,'+base64.b64encode(open(ф,'rb').read()).decode()
аква='''<filter id="а" color-interpolation-filters="sRGB" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="ЧАСТ" numOctaves="3" seed="7" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  .9 0 0 0 -.3" result="w"/><feComposite in="w" in2="SourceAlpha" operator="in" result="в"/><feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="в"/></feMerge></filter>'''
def svg(vb,тіло,час='.022'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"><defs>{аква.replace("ЧАСТ",час)}</defs>{тіло}</svg>'
KP=svg('0 28 290 370',f'''
<clipPath id="н"><path d="M0 400V250H102L106 262L114 274Q150 283 186 273L184 250H290V400Z"/></clipPath>
<g><path d="M112 215L112 277Q150 285 188 276L188 235Z" fill="{К}"/>
<path d="M113 205V276M187 232V275" stroke="{Б}" stroke-width="5.5" fill="none"/></g>
<image href="{р('kahlia-portret-ж.png')}" width="290" height="400" clip-path="url(#н)"/>
<g stroke-linecap="round" stroke-linejoin="round">
<path d="M100 120C100 80 150 70 196 78C222 84 231 104 231 128V188C230 222 212 252 184 254C150 256 112 236 104 196Z" fill="{К}" stroke="{Б}" stroke-width="5.5"/>
<path d="M104 160C96 148 82 152 83 168C84 184 96 194 106 190Z" fill="{К}" stroke="{Б}" stroke-width="5"/><path d="M92 164Q99 166 98 178" stroke="{Б}" stroke-width="3" fill="none"/>
<path d="M102 176C92 150 82 142 78 118C72 76 104 42 152 38C196 32 236 52 238 88C239 104 236 116 232 126C228 108 218 98 204 94C176 104 146 100 126 104C120 122 118 140 116 158L114 178Z" fill="{Б}"/>
<path d="M112 84C126 62 156 52 192 56M124 92C138 78 160 70 190 72" stroke="{К}" stroke-width="3.2" fill="none"/>
<path d="M102 170L117 168C118 190 128 202 142 204C156 206 162 196 178 193C188 191 194 194 199 197C206 193 216 194 222 200C228 200 230 194 232 186C234 226 214 260 184 261C146 262 108 238 102 170Z" fill="{Б}"/>
<path d="M176 212Q196 218 214 211Q196 224 176 212Z" fill="{К}"/>
<path d="M130 139C142 127 166 126 184 137M199 138C208 128 222 124 230 126" stroke="{Б}" stroke-width="7.5" fill="none"/>
<path d="M133 156Q157 134 181 156Q157 170 133 156Z" fill="#FFF7EA" stroke="{Б}" stroke-width="4"/><circle cx="157" cy="153" r="8.6" fill="{Б}"/>
<path d="M203 156Q217 136 231 146V158Q216 164 203 156Z" fill="#FFF7EA" stroke="{Б}" stroke-width="4"/><circle cx="218" cy="151" r="7.6" fill="{Б}"/>
<path d="M196 142C200 158 206 170 211 183C208 189 201 187 196 190" stroke="{Б}" stroke-width="5" fill="none"/>
</g>''')
точки=''.join(f'<circle cx="{x}" cy="{y}" r="2.4"/>' for y in range(122,206,14) for x in (118,133))
KF=svg('30 12 226 448',f'''<g stroke-linecap="round" stroke-linejoin="round" stroke="{Б}" stroke-width="3">
<g>
<path d="M76 232C70 240 70 256 78 262C84 264 90 256 90 238ZM166 232C166 256 172 264 178 262C186 256 186 240 180 232Z" fill="{К}"/><path d="M80 246L82 254M176 246L174 254" fill="none"/>
</g><g filter="url(#а)" stroke="none"><path d="M104 226L98 262L100 420H122L126 300L130 420H152L156 262L148 226Z" fill="#7A4A2E"/></g>
<g filter="url(#а)" stroke="none"><path d="M112 100H140L148 226H104Z" fill="#17885A"/>
<path d="M112 98C96 98 88 102 84 116L66 230L88 234L96 190L92 290L112 292L110 226Z" fill="#E3A21C"/><path d="M140 98C158 98 166 102 170 116L188 230L166 234L158 190L162 290L142 292L144 226Z" fill="#E3A21C"/></g>
<g fill="none">
<path d="M98 290L100 420H122L126 300L130 420H152L156 290" /><path d="M126 232V300"/>
<path d="M112 98C96 98 88 102 84 116L66 230L88 234L98 124M112 100L108 292L90 290L95 200M140 98C158 98 166 102 170 116L188 230L166 234L156 124M142 100L146 292L164 290L159 200"/>
<path d="M108 226H146" stroke-width="7" stroke-linecap="butt"/><path d="M93 262H104M150 262H161"/>
<g fill="{Б}" stroke="none">{точки}<circle cx="103" cy="150" r="2.6"/><circle cx="101" cy="184" r="2.6"/><circle cx="151" cy="150" r="2.6"/><circle cx="153" cy="184" r="2.6"/><circle cx="100" cy="218" r="2.6"/><circle cx="154" cy="218" r="2.6"/></g>
<path d="M100 418V438C92 442 84 446 84 454H122V418ZM130 418V438C122 442 114 446 114 454H152V418Z" fill="{Б}"/>
<path d="M116 74L115 90H141L140 66Z" fill="{К}"/>
<path d="M140 82C160 76 176 86 192 82C204 78 212 74 222 76V94C210 92 202 96 192 98C176 102 160 96 142 98Z" fill="{К}"/>
<path d="M154 80V97M168 82V99M198 80V97" stroke-width="7" stroke-linecap="butt"/><path d="M183 83V99" stroke-width="10" stroke-linecap="butt"/><path d="M212 77V94" stroke-width="5"/><path d="M222 78H227M222 83H227M222 88H227M222 93H227" stroke-width="2"/>
<path d="M112 82C104 84 104 98 112 101C122 105 134 105 142 101C150 98 150 84 142 82C134 86 122 86 112 82Z" fill="{К}"/><path d="M119 85V103M134 85V103" stroke-width="7" stroke-linecap="butt"/>
<path d="M112 36C109 42 110 46 107 50L101 57C101 60 105 60 106 61C104 64 105 66 105 70C105 78 112 80 120 79C130 78 140 70 142 58L140 30H116Z" fill="{К}"/>
<path d="M110 38C108 26 118 18 130 18C146 18 154 30 151 46C150 56 147 66 142 74L139 62C141 54 136 50 134 56L132 46C130 38 124 38 118 35Z" fill="{Б}"/>
<path d="M133 54L136 66C139 72 136 78 128 81C118 84 106 82 104 74C103 70 104 66 106 64L114 63C120 64 128 64 133 54Z" fill="{Б}"/><path d="M106 69.5H112" stroke="{К}" stroke-width="1.6"/>
<path d="M111 42Q117 38 124 42" stroke-width="3.2"/><path d="M111 48Q117 43 123 48Q117 52 111 48Z" fill="#FFF7EA" stroke-width="1.8"/><circle cx="116.500" cy="47.600" r="2.300" fill="{Б}" stroke="none"/>
</g></g>''','.05')
Г='#332F30';Ш='#DDBBA0';Т='#CDAA8E';М='#EDE1CD';О='#C67946';Ч='#B34431'
NP=svg('0 0 313 398',f'''<path d="M196 160V222L186 236L140 250V200Z" fill="{Ш}"/><path d="M146 210L176 194L140 248Z" fill="{Т}"/>
<path d="M139 236L188 226L200 206L156 364L114 372Z" fill="{М}"/><path d="M143 250L160 243L168 262L150 366L128 370Z" fill="{Ч}"/>
<path d="M36 276L142 216L118 372L2 398ZM199 204L296 256L311 324L148 364Z" fill="{Г}"/><path d="M142 216L118 372L92 300L112 288L98 270ZM199 204L148 364L206 296L190 280L214 262Z" fill="#46403F"/>
<path d="M84 74L200 60L204 172L186 196L146 212L122 206L98 172L84 118Z" fill="{Ш}"/>
<path d="M78 92C70 52 92 20 134 12C186 2 226 30 226 82L214 158L203 176L201 124L188 96L120 78L84 96Z" fill="{Г}"/><path d="M203 122L216 118L214 146L203 152Z" fill="{Т}"/>''')
NF=svg('0 0 153 468',f'''<path d="M44 226L40 440H62L78 268L92 440H114L110 226Z" fill="{О}"/>
<path d="M60 72L84 64L88 232L56 236Z" fill="{М}"/><path d="M68 78L78 75L83 170L76 184L68 172Z" fill="{Ч}"/>
<path d="M64 66L26 86L6 226L24 232L38 160L34 300L66 296L62 170ZM82 62L124 82L146 156L132 196L122 194L118 292L80 296L76 176Z" fill="{Г}"/>
<path d="M40 142L46 216L38 218ZM112 142L122 158L116 186Z" fill="#FBF6E9"/><path d="M8 226L24 231L20 246L10 244Z" fill="{Ш}"/><path d="M122 194L132 196L124 208L116 204Z" fill="{Ш}"/>
<path d="M40 438H62L62 460H16C18 450 32 448 40 438ZM92 438H114C122 448 136 450 138 460H92Z" fill="{Г}"/>
<path d="M66 50L86 46L84 66L70 82L64 70Z" fill="{Т}"/><path d="M50 20L86 18V48L72 60L62 60L54 48Z" fill="{Ш}"/><path d="M48 30C46 14 56 4 70 3C86 2 94 14 92 28L87 50L84 34L78 26L60 22Z" fill="{Г}"/>''')
В='#820010'
VP=svg('0 0 399 398',f'''<path fill="{В}" fill-rule="evenodd" d="M144 268C150 240 140 222 126 204C104 176 94 142 100 106C108 50 154 8 212 6C262 4 300 26 312 62C318 76 314 88 312 98C312 110 322 122 334 140C338 148 330 152 324 156C322 162 328 166 326 172L320 176C326 180 326 186 320 190C326 202 326 218 314 226C296 236 274 232 256 234C248 244 246 256 248 268C292 288 336 300 372 330C388 346 394 372 397 398H2C6 372 14 346 32 330C62 302 108 290 144 268Z
M118 108C126 66 164 34 210 30C172 50 142 82 134 128C128 124 122 118 118 108Z M152 124C160 88 204 62 262 58C284 58 298 66 302 76C264 74 226 84 200 104C186 116 180 132 178 154C166 148 156 138 152 124Z
M196 142C208 138 216 148 212 160C208 170 200 174 194 170C200 162 200 152 196 142Z"/>
<path fill="#FBF6E9" d="M146 284L196 398H150L96 330L122 322L108 306ZM246 284L204 398H250L302 330L276 322L290 306Z"/><path fill="{В}" d="M186 300H210L216 318L206 330L214 398H182L190 330L180 318Z"/>''')
VF=svg('0 0 181 468',f'''<path fill="{В}" fill-rule="evenodd" d="M76 76C78 64 72 58 68 48C60 24 74 2 100 2C120 2 130 12 130 24C130 30 130 32 134 38C138 42 134 44 133 46L134 50C134 60 128 64 114 63C112 68 112 72 113 77L146 92C156 98 158 110 160 122L176 226L160 232L150 178L152 268H118L122 440L140 456V464H100V440L92 292L80 440V464H36V456L56 440L58 268H26L30 178L22 232L4 226L22 122C24 108 28 98 38 92Z
M72 34C74 20 86 12 98 10C86 18 80 28 80 42ZM86 38C90 24 106 18 122 20C108 26 100 34 98 48Z
M78 84L64 92L74 104L62 110L90 190ZM110 84L126 92L116 104L128 110L96 190Z M90 104H98L100 112L97 118L102 160L93 176L87 160L91 118L88 112Z
M40 130L46 200L36 150ZM142 130L136 200L146 150Z M66 214C54 222 46 236 46 254C58 246 66 232 66 214ZM114 214C126 222 134 236 134 254C122 246 114 232 114 214Z M88 200H92L91 262H89Z M66 276L70 420L64 430ZM112 276L110 420L114 430Z"/>
<path fill="{В}" d="M6 232L20 236C22 246 20 256 12 262C6 254 4 242 6 232ZM174 232L160 236C158 246 160 256 168 262C174 254 176 242 174 232Z"/>''')
В_усі={'kahlia-portret':(KP,290,370),'kahlia-postat':(KF,226,448),'klyny-portret':(NP,313,398),'klyny-postat':(NF,153,468),'vytynanka-portret':(VP,399,398),'vytynanka-postat':(VF,181,468)}
for н,(с,ш,в) in В_усі.items(): open(н+'.svg','w').write(с.replace('<svg ',f'<svg width="{ш}" height="{в}" ',1))
