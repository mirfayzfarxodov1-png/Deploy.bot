const paths={
plus:'M12 5v14M5 12h14', x:'M6 6l12 12M6 18L18 6', check:'M4 12l5 5L20 6',
panels:'M3 4h18v16H3zM9 4v16M9 10h12',grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
bot:'M5 7h14a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9a2 2 0 012-2M12 7V3H9M8 12v3M16 12v3M1 12v3M23 12v3',
bookmark:'M5 4Q5 2 7 2H17Q19 2 19 4V22L12 17L5 22Z',
upload:'M4 15v5h16v-5M12 16V3m-5 5 5-5 5 5',download:'M4 16v4h16v-4M12 3v12m-5-5 5 5 5-5',
book:'M12 6Q7 3 2 5V19Q7 17 12 20Q17 17 22 19V5Q17 3 12 6V20',
plane:'M2 11L22 3L18 21L11 16L8 19L8 14L17 8L6 13Z',external:'M6 18L18 6M6 6h12v12',
menu:'M3 6h18M3 12h18M3 18h18',home:'M3 10L12 3L21 10V21H15V14H9V21H3Z',right:'M9 6l6 6-6 6',down:'M6 9l6 6 6-6',
moon:'M21 13A9 9 0 1111 3A8 8 0 0021 13Z',sun:'M17 12A5 5 0 117 12a5 5 0 0110 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
rocket:'M8 10Q13 2 21 3Q22 11 14 16ZM9 9H5L2 14H8M15 15V19L10 22V16M6 17L3 21L7 19M16 8a1 1 0 102 0a1 1 0 10-2 0',
arrow:'M3 12h17m-6-6 6 6-6 6',tune:'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 11-4 0 2 2 0 014 0M17 17a2 2 0 11-4 0 2 2 0 014 0',
code:'M7 7L2 12l5 5M17 7l5 5-5 5m-3-14-4 18',copy:'M8 8h13v13H8zM3 16V3H16',
spark:'M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3M19 2v6m-3-3h6',
chat:'M4 3h16q2 0 2 2v11q0 2-2 2H9L3 22V5Q3 3 4 3M8 9h9M8 13h5',
restart:'M3 11a9 9 0 119 10q-5 0-8-5M3 4v7h7',send:'M2 3L22 12L2 21L5 12ZM5 12H22',
edit:'M15 5l4 4M4 15L17 2l5 5L9 20l-6 1z',trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
up:'M6 15l6-6 6 6',exit:'M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5'
}
const icon=name=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[name]+'"/></svg>'
document.querySelectorAll('[data-i]').forEach(e=>e.outerHTML=icon(e.dataset.i))
const themes=[
 ['#ffe2ec','#ffbcd9','#fa91bb','#d32e84','#ae2169'],
 ['#e5e4ff','#ccc5ff','#9885ff','#5140d1','#5544b7'],
 ['#dcf8f4','#afece0','#49d9c7','#078577','#007066'],
 ['#e1efff','#b5d8ff','#73b3ff','#2651ce','#164fa4'],
 ['#fff0d8','#ffd497','#ffb646','#e66026','#b54d12'],
 ['#f2e4ff','#dfbaff','#bd87f8','#8d37ce','#7837a9']
]
function themeOf(i){return i===1?0:i<11?1:i<21?2:i<31?3:i<41?4:5}
let artId=0
function art(index){
 const n=++artId,[,,c,d]=themes[index]
 const g='url(#c'+n+')',h='url(#h'+n+')'
 const figures=[
 '<g transform="rotate(-12 50 50)">'+[0,72,144,216,288].map(a=>'<path transform="rotate('+a+' 50 50)" d="M50 54C21 31 31 3 44 8L50 16L56 8C71 4 79 31 50 54" fill="'+g+'" stroke="#fff3f9" stroke-width="1.4"/>').join('')+'<circle cx="50" cy="50" r="12" fill="#ffda7b" stroke="#fff5af" stroke-width="3"/><circle cx="46" cy="47" r="4" fill="#fffade"/></g><path d="M83 19Q87 4 98 12Q95 24 83 19" fill="#fc669b"/>',
 '<g transform="rotate(-12 50 50)"><rect x="10" y="31" width="80" height="55" rx="10" fill="'+g+'"/><rect x="10" y="33" width="80" height="13" rx="2" fill="#332d63"/><g transform="rotate(-15 11 33)"><rect x="10" y="19" width="80" height="14" rx="4" fill="#41366f"/><path d="M18 19h12l-8 14H11zm22 0h12l-8 14H32zm22 0h12l-8 14H54z" fill="white"/></g><path fill="white" d="M18 33h12l8 13H26zm22 0h12l8 13H48zm22 0h12l8 13H70zM43 53Q42 51 46 52L65 63Q68 65 65 67L46 77Q42 78 43 75Z"/></g>',
 '<g transform="rotate(10 50 50)"><path d="M13 28H81L94 79L80 88H16Q8 86 10 78Z" fill="'+d+'"/><path d="M13 28L76 28L80 88H16Q8 86 10 78Z" fill="'+g+'"/><path d="M29 35V24C29 0 62 0 62 24V35" fill="none" stroke="#13665e" stroke-width="6" stroke-linecap="round"/><path d="M31 50C32 71 59 71 60 50" stroke="white" stroke-width="5" stroke-linecap="round" fill="none"/></g>',
 '<g transform="rotate(-10 50 50)"><path d="M5 35L50 59L95 35V48L50 73L5 48Z" fill="#2044ae"/><path d="M23 40V71Q50 94 77 71V40" fill="'+g+'"/><path d="M3 35L50 9L97 35L50 61Z" fill="'+g+'" stroke="#a0d8ff" stroke-width="2"/><path d="M50 35L86 52V79" stroke="#ffca4d" stroke-width="4" fill="none"/><circle cx="50" cy="35" r="6" fill="#fdfaaf"/><path fill="#ffc549" d="M81 87L84 70H89L92 87Z"/></g>',
 '<g transform="rotate(10 50 50)"><rect x="11" y="60" width="78" height="26" rx="13" fill="'+g+'"/><rect x="8" y="47" width="84" height="21" rx="10" fill="#904434"/><path fill="#ffe362" d="M8 50H92L69 69L52 54L38 61Z"/><path d="M11 46Q19 58 29 48T51 48T72 48T91 46" fill="none" stroke="#69b750" stroke-width="9"/><path d="M8 42C8 0 92 0 92 42Q92 46 87 46H13Q8 46 8 42" fill="'+g+'"/><path d="M29 28l5-2m12-5 4 2m14 5 4 3M46 35l4-2" stroke="#fff7d7" stroke-linecap="round" stroke-width="4"/></g>',
 '<g transform="rotate(10 50 50)"><rect x="10" y="22" width="80" height="62" rx="22" fill="'+g+'"/><path d="M50 11V23" stroke="'+d+'" stroke-width="6"/><circle cx="50" cy="10" r="8" fill="'+g+'"/><rect x="19" y="35" width="62" height="34" rx="16" fill="#432363"/><path d="M37 48v7M63 48v7" stroke="#fff" stroke-linecap="round" stroke-width="7"/></g>'
 ]
 return '<svg class="art" viewBox="0 0 100 100" aria-hidden="true"><defs><linearGradient id="c'+n+'" x2=".35" y2="1"><stop stop-color="white"/><stop offset=".26" stop-color="'+c+'"/><stop offset="1" stop-color="'+d+'"/></linearGradient></defs>'+figures[index]+'</svg>'
}
