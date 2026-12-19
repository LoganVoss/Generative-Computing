"""Build the research article. Requires macOS Supplemental fonts and ReportLab."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as color
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from html import escape
from math import log10, log2
import json,sys,re,os

ROOT=Path(__file__).resolve().parents[1]
def load(k):return json.loads((ROOT/k).read_text())
fonts=Path('/System/Library/Fonts/Supplemental')
for name,path,idx in [('T','Iowan Old Style.ttc',1),('TI','Iowan Old Style.ttc',2),
                      ('B','Charter.ttc',0),('BI','Charter.ttc',1),('BB','Charter.ttc',3),
                      ('BBI','Charter.ttc',2),('A','Arial.ttf',0),('AB','Arial Bold.ttf',0),
                      ('M','Andale Mono.ttf',0)]:
    fm.registerFont(TTFont(name,str(fonts/path),subfontIndex=idx))
fm.registerFontFamily('B',normal='B',bold='BB',italic='BI',boldItalic='BBI')
fm.registerFontFamily('A',normal='A',bold='AB',italic='A',boldItalic='AB')
W,H=612,792
L,R=51,561
D=R-L
navy='#0B2540'; ink='#13283B';blue='#104FAA';sea='#007973';grey='#475F72';soft='#DAE4EA'
light='#F0F6FA'; red='#B5432B'; cyan='#A9DEDF'; white='#FFFFFF';slate='#688196'
file=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'Generative Computing.pdf'
# Fix the publication timestamp for byte-stable builds of this edition.
os.environ['SOURCE_DATE_EPOCH']='1797672360'
c=canvas.Canvas(str(file),pagesize=(W,H),pageCompression=1,invariant=1)
c.setTitle('Generative Computing')
c.setAuthor('Logan Voss')
c.setSubject('Zenith Mesh IV | Equation discovery, lossless reconstruction and computation')
c.setCreator('Voss Research • ReportLab')
c.setKeywords('information theory, generative computing, program synthesis, source coding, Zenith Mesh IV')
page=0;y=0
def label(x,t,s,font='A',size=10,col=ink,align='l'):
    s=str(s)
    for u in s:
        if ord(u) not in fm.getFont(font).face.charWidths:
            print('glyph',repr(u),font,page)
    c.setFont(font,size);c.setFillColor(color(col))
    {'r':c.drawRightString,'l':c.drawString,'c':c.drawCentredString}[align](x,H-t,s)
def line(x,y1,x2,y2,col=soft,w=.65):
    c.setLineWidth(w);c.setStrokeColor(color(col));c.line(x,H-y1,x2,H-y2)
def rect(x,y0,w,h,col):
    c.setFillColor(color(col));c.rect(x,H-y0-h,w,h,fill=1,stroke=0)
def dot(x,t,r,col):
    c.setFillColor(color(col));c.circle(x,H-t,r,stroke=0,fill=1)
def paragraph(s,size=11.9,leading=15.35,after=9,font='B',col=ink,indent=0,width=None,place=None):
    global y
    x,top=(L+indent,y) if place is None else place
    sty=ParagraphStyle('text',fontName=font,fontSize=size,leading=leading,textColor=color(col),
                       splitLongWords=0,allowWidows=0)
    s=s.replace('log₂','log<sub>2</sub>').replace('ⁿ','<super>n</super>').replace('⁻³','<super>−3</super>')
    for ch,g in zip('ᵖᑫᵈ','pqd'):
        s=s.replace(ch,'<super>'+g+'</super>')
    par=Paragraph(s,sty)
    w,h=par.wrap(width or D-indent,1000)
    par.drawOn(c,x,H-top-h)
    if place is None:y=top+h+after
    return h
P=paragraph
def small(s,after=11):
    P(s,9.45,12.5,after,'A',grey)
def cap(s):
    P(s,9.3,12.2,12,'A',grey)
def head(s):
    global y
    y+=4
    label(L,y+12,s,'AB',12.5,navy);y+=21
def eq(s,no=None,sz=14):
    global y
    if fm.stringWidth(s,'B',sz)>D-40:print('long eq',page,s)
    rect(L,y+1,D,32,light)
    s=s.replace('log₂','log<sub>2</sub>').replace('x^(p − a)','x<super>p − a</super>').replace('y^(q − b)','y<super>q − b</super>')
    for ch,g in zip('ᵖᑫᵈ','pqd'):
        s=s.replace(ch,'<super>'+g+'</super>')
    s=re.sub(r' {6,}', '&#160;&#160;&#160;|&#160;&#160;&#160;',s)
    p=Paragraph(s.replace(' < ',' &lt; '),ParagraphStyle('eq',fontName='B',alignment=1,fontSize=sz,leading=sz+3,textColor=color(navy)))
    w,h=p.wrap(D-40,100)
    if h>26:print('eq overflow',page)
    p.drawOn(c,L+20,H-y-17-h/2)
    if no:label(R-8,y+21,'('+str(no)+')','A',9.5,grey,'r')
    y+=43
def tag(s):
    global y
    label(L,y+10,s.upper(),'AB',9,blue);y+=20
def note(s,accent=sea):
    global y
    height=P(s,12,15.2,0,'B',navy,0,D-19,(L+13,y+2))
    rect(L,y+1,2.2,height+4,accent)
    y+=height+15
def start(sec,title=None,subtitle=None):
    global page,y
    if page: finish()
    page+=1
    c.bookmarkPage('p'+str(page))
    c.addOutlineEntry(title or 'Generative Computing','p'+str(page))
    label(L,32,'GENERATIVE COMPUTING','AB',8.6,navy)
    label(R,32,'ZENITH MESH IV     /     RESEARCH PREPRINT','AB',8.5,grey,'r')
    line(L,41,R,41,navy,1)
    y=57
    if title:
        label(L,y+9,sec.upper(),'AB',9.5,blue)
        y+=22
        size=min(26.7,D*26.7/fm.stringWidth(title,'T',26.7))
        label(L,y+size,title,'T',size,navy)
        y+=size+12
        if subtitle:P(subtitle,13.45,17.2,15,'BI',grey)
def finish():
    global y
    print('page',page,'end',round(y,1),'OVER' if y>745 else '')
    line(L,749,R,749)
    label(L,765,'Logan Voss     /     Voss Research     /     19 December 2026','A',8.6,grey)
    label(R,765,f'{page:02d}','AB',9.5,blue,'r')
    c.showPage()
def table(headers,rows,widths,al=None,hi=(),f=10.1,rh=22,after=10):
    global y
    ww=[v*D/sum(widths) for v in widths]
    al=al or ('l'+'r'*(len(ww)-1))
    def row(r,top,hh,bg=None,fg=ink,bold=False,fs=f):
        if bg:rect(L,top,D,hh,bg)
        x=L
        for v,s,a in zip(ww,r,al):
            font='AB' if bold else 'A'
            size=min(fs,fs*(v-12)/max(fm.stringWidth(str(s),font,fs),.1))
            if size<8.2:print('small table',page,s,size)
            label(x+6 if a=='l' else x+v-6,top+hh/2+size*.34,s,font,size,fg,a)
            x+=v
    row(headers,y,22,navy,white,True,9.4)
    y+=22
    for k,r in enumerate(rows):
        row(r,y,rh,light if k in hi else None,blue if k in hi else ink,k in hi)
        y+=rh
        line(L,y,R,y,soft,.5)
    y+=after
def bars(data,maximum=None,spacing=26,offset=145,valuesize=10.6):
    global y
    peak=maximum or max(d[1] for d in data)
    for name,v,co in data:
        label(L,y+13,name,'A',10.2,ink)
        rect(L+offset,y+4,(D-offset-83)*v/peak,10,co)
        label(R-2,y+13,f'{v:,}','AB',valuesize,co if co in (blue,sea,red) else ink,'r')
        y+=spacing
    y+=1
def code(s):
    global y
    label(L+8,y+13,s,'M',10,blue)
    y+=24

start('Paper')
label(L,75,'INFORMATION THEORY     /     ORIGINAL RESEARCH','AB',9.5,blue)
label(L,133,'Generative Computing','T',44,navy)
label(L,163,'Discovering equations for byte-exact reconstruction','BI',20,grey)
label(L,194,'Logan Voss','AB',12,navy)
label(R,194,'Independent research    /    Preprint 1.0','A',10,grey,'r')
line(L,208,R,208)
y=223
tag('Abstract')
P('An archive can store an observation once and regenerate many of the records made from it. The difficult part is finding the relationship without being given the finished equation. Zenith Mesh IV composes programs from primitive operations, measures the bytes required to execute them and checks the output against the original files.')
P('From 32 prepared neural-recording files, the search selected five programs. On 64 other files, those programs reproduced 320 arrays totaling <b>2,753,976 bytes</b> before any correction. The complete test archive was 26.13% smaller than the same layout with the programs disabled. A grouped calculation also recovered 2,880 exact matrix entries without expanding the trial design.')
P('In a separate galaxy catalogue, a predictor missed all 48 withheld energy strings yet matched every string to its row when given the unordered values. A subsequent interval analysis found six coupled equations. Within a fixed grammar, three rows identify their discrete structure and every pair admits a rival. A failed image transfer shows why predictions and completed archives require separate tests.')
y+=5
tag('Figure 1   /   Held-out array files, bytes on disk')
bars([('Original NPZ files',880391,slate),('Named solid XZ',757496,slate),('Column layout only',521344,slate),('Mesh IV',385106,blue)],spacing=24)
cap('All 64 files were restored exactly. The layout comparison uses identical framing, metadata and XZ settings. The chart assumes installed readers. Section 17 charges the complete delivery.')
line(L,y,R,y); y+=10
P('<b>Evidence.</b> The offline package restores 112 files. All experiments use the supplied archive. Discovery is bounded by the search language and the available observations.',11,14,6)
small('AI-assisted research and writing. This preprint has not undergone external peer review.')

start('01   /   Research question','What must the receiver still be told?',
      'A table may contain both a measurement and several calculations made from it. Which columns should travel, and which can a machine regenerate?')
P('An experimenter records responses to stimuli and stores totals for each stimulus. Anyone with the responses and assignments can recalculate the totals. Can the encoder discover the calculation, choose the inputs to keep and reproduce the totals byte for byte?')
P('Here <b>generative computing</b> means storing a verified executable relationship and using it for recovery or for a specified calculation. The term <b>Level VI</b> denotes a testable step in the Zenith program. The encoder receives operations and a search budget. It chooses operands, parents and compositions whose finished expressions were absent from the input instructions.')
P('Mesh II reported that a second audio decoder predicted all 781 corrections. Mesh III traced 461,723 bit differences to signs of floating-point zeros [5]. Mesh IV asks how far a search can go when it must construct the equation itself.')
head('Four questions with different tests')
table(['Hypothesis','Decisive observation','Result'],[
 ('H1   Composition saves space','Fewer bytes than the same literal layout','Supported'),
 ('H2   Rules transfer across files','Exact arrays before patches on 64 files','Supported'),
 ('H3   Rounded values share an input','A common hidden value fits each row','Compatible'),
 ('H4   Image corrections transfer','Fewer misses and fewer bytes in HD','Failed')],[192,223,95],'lll',f=9.65,rh=25)
small('A common numerical input need not establish physical origin. H3 is an exploratory question formulated after observing point-prediction failures.')
head('How to read the evidence')
P('The 32-to-64 transfer tests generalization with a frozen plan. The minimum number of rows needed to identify a structure is a separate mathematical question. The catalogue result is a retrospective certificate developed after the initial prediction test.')
note('<b>Lossless recovery</b> requires matching names and file bytes. <b>Prediction</b> is measured before correction. <b>Identification</b> asks whether another permitted explanation survives. All three quantities can differ.')
small('Reading guide   /   Array programs and direct queries, pp. 5–7. Astronomy, pp. 8–16. Images, p. 17. Delivery, implications and sources, pp. 18–20.')

start('02   /   Mathematical setting','A complete price for reconstruction',
      'A short instruction is useful only when the receiver has everything needed to run it.')
P('Let a collection consist of finite byte strings with names. An acyclic plan stores some records as literals. For every other record j it supplies a program g, indices of earlier records P, any parameters, and an exact correction e. The reader evaluates g on the already reconstructed parents, then applies e. For equal lengths, bytewise XOR is sufficient.')
eq('prediction = g(P)                 original = prediction XOR e',1)
P('A correction can itself be generated. A second program earns its place when its full description plus the new corrections costs fewer bytes than the old correction packet. Lengths below refer to serialized bytes. A shared item is charged once within the declared delivery.')
eq('L = L(roots) + L(programs) + L(corrections) + L(framing) + L(reader)',2,13.4)
P('Framing includes names, lengths, ordering, formats, references, integrity checks and padding. Constants and selectors are part of the program. When several fields are compressed together, their combined stream length is measured directly. Assigning an exact number of compressed bytes to each input symbol would be misleading.')
head('Why optimization is over a plan')
P('If a table and its list of distinct rows are both present, either may be cheap to derive from the other. Choosing both as derivatives would leave the receiver without a starting point. A plan must retain enough roots for every derived object to be reached. Section 4 gives an exact optimization for additive costs. Section 7 uses a heuristic when fields share a compressor.')
head('Why a large ratio is possible')
P('Suppose a fixed-length object has N admissible forms once the context is known. A fixed-width index needs at least the ceiling of log₂ N bits. An enumerable family attains that length by ranking its members. A family can grow much more slowly than its raw representation, so its attainable compression ratio can grow without bound.')
P('For arbitrary n-bit strings, fewer than n bits give only 2ⁿ minus one shorter strings. Some inputs must therefore stay as long or grow. The research question is which restrictions real data reveal, and what their discovery saves once the decoder is paid for.')
small('Formal background in the supplied Zenith series [1–4]. The exact finite calculations are revisited on page 19.')

start('03   /   Experimental design','Which observations were withheld?',
      'Files, rows and pixels provide different kinds of evidence. They are counted separately throughout.')
table(['Source and target','Development','Evaluation','Information available'],[
 ('Neural data [8]','32 NPZ files','64 other files','Same schema, new units'),
 ('M31 catalogue [9]','First 70 rows','Last 48 rows','Other columns in each row'),
 ('Radial profile [9]','First 20 rows','Last 14 rows','Other columns in each row'),
 ('Luma masks [10]','7 PAL images','7 HD images','Matched design, two axes')],[124,107,104,175],'llll',f=9.7,rh=25)
P('The array files came from two prepared selections of the Mante recordings. The test set excludes every fit unit. The two samples share animals, an experimental procedure and ten session labels. Source file names and hashes are disjoint. The 64 test files contain 85,501 unit-level rows and 1,282,515 binned count values.')
P('For both astronomical tables the search reads prefix rows and sees anonymous numeric columns. It can use source values in the same row. The report scores only fields selected for modeling, with already corrected parents. This is conditional prediction. It does not forecast a galaxy’s next measurement.')
P('The image experiment uses the fourteen matched files recoverable from the Zenith 442 evidence packet [6]. The older study selected these successes from a larger collection. Every target pays for its own central row and column. Matched filenames identify the design. Neither prevalence in ordinary images nor discovery of the matching pairs is being estimated.')
head('How the split was enforced')
P('Each primary search wrote its program choices and source hashes before scoring the evaluation partition. The test commands load those choices. Search languages were designed with knowledge of the development schemas and examples. The files come from one existing research library. These internal records are reproducible commitments, without an independent timestamp or external preregistration.')
note('All later changes of grammar, anchor choice, interval analysis and lag search are labeled exploratory. A replay on the same bytes never increases the reported sample size.')
small('Evidence   /   Each study has a results/freeze.json file. Input provenance and archive boundaries are in SOURCES.md.')


start('04   /   Program synthesis','One relation, three calculations',
      'The same assignment can expand a small table, count its uses and collect observations into groups.')
P('The encoder receives ten typed arrays per file in a fixed order. Their names are withheld from expression search. Let F be the chosen vector of group labels. Let U contain its distinct labels in ascending order. Each entry of the matrix M is one if trial i has label U[g] and zero otherwise. The codebook C has one row per group. Y holds the observed counts.')
eq('M[i,g] = 1{F[i] = U[g]}        X = MC        G = Mᵀ1        S = MᵀY',3,14)
tag('Figure 2   /   A six-trial illustration')
for j,(title,x) in enumerate([('Trial label',L),('Membership M',L+85),('Response',L+211),('Group',L+315),('Count G',L+378),('Sum S',L+458)]):
    label(x,y+9,title,'AB',9,grey)
for i,(g,z) in enumerate([(1,2),(0,4),(2,1),(1,5),(0,3),(1,2)]):
    row=y+16+i*14
    label(L+18,row+10,g,'A',10,ink)
    for k,fg in enumerate([navy,blue,sea]):
        rect(L+87+28*k,row,26,12,fg if k==g else light)
    label(L+233,row+10,z,'A',10,ink)
for i,(n,s) in enumerate([(2,7),(3,9),(1,1)]):
    yy=y+37+i*16
    rect(L+317,yy,22,13,[navy,blue,sea][i])
    label(L+328,yy+10,i,'AB',9,white,'c')
    label(L+394,yy+10,n,'AB',10,ink,'c');label(L+474,yy+10,s,'AB',10,ink,'c')
line(L+282,y+19,L+282,y+99)
y+=109
cap('Only one entry in each membership row is active. For group 1 the three observations are 2, 5 and 2. Their sum is 9. The experiment runs this calculation in 15 time bins per unit.')
head('How the encoder chose these equations')
P('The grammar supplies sorted uniqueness, shape and range operations, elementary arithmetic, reductions, transpose, outer equality and matrix multiplication. It builds arithmetic expressions from leaves and shallow variants, then relations across discrete axes and their products or sums. The encoder proposed 919 distinct programs. Nineteen matched a non-input target on the first file and all 19 survived the 32-file check.')
P('Every exact program competes with literal XZ storage. For a decoded set A, the least additional cost to reach A plus slot j is the least previous cost plus the cheapest action for j whose parents lie in A. Start with zero at the empty set and visit all 1,024 subsets. Every acyclic plan has a topological order, and every path gives such a plan. Induction on set size proves optimality for these additive packet costs.')
small('Test   /   arrays/search.py and arrays/test_invariants.py. Brute force checks 64 small instances against every order. The result is conditional on the generated candidates and fixed record format.')

start('05   /   Array transfer','Five programs survived 64 new files',
      'The reader regenerated half the arrays without reading a single correction byte.')
P('The plan retains Y, C, F, fold labels and validation masks. It emits five prefix expressions totaling 22 bytes. For each unit, it obtains scale by taking the column maxima of C, then divides C by those maxima. Equation 3 generates the three larger derived arrays.')
table(['Generated slot','Stored code','Array bytes','Literal XZ','Misses'],[
 ('Trial design X','@eFuFC','2,052,024','88,780','0'),
 ('Grouped sums S','@euFFB','552,960','45,516','0'),
 ('Normalized codebook','/CE','110,592','772','0'),
 ('Group counts G','seFuF','36,864','1,092','0'),
 ('Column scale','mC','1,536','100','0'),
 ('Five slots per unit','22 bytes','2,753,976','136,260','0')],[157,89,103,92,69],'llrrr',(5,),rh=22.5)
cap('B is the input Y. The operators @, e, u, s and m denote matrix product, outer equality, sorted uniqueness, sum and maximum. Literal XZ is measured per slot across all test units. Misses count differing payload bytes.')
head('An ablation with identical accounting')
P('The literal layout costs 521,344 bytes. Limiting the program to one operation reduces this to 519,675. Two operations tie that result. With the full grammar, the cost is <b>385,106 bytes</b>. The difference from the literal layout is exactly 136,260 bytes of removed streams less 22 bytes of instructions. The design and sums account for 134,284 of the 136,238 bytes saved.')
eq('385,106 = 381,608 + 3,408 + 22 + 20 + 40 + 8',4,14.5)
P('The six terms are literal streams, compressed metadata, instructions, slot and program lengths, body lengths, and the outer header. Metadata includes names, dimensions, order, types and digests. Zero-length patch fields remain charged. The original NPZ files occupied 880,391 bytes. Adding the 3,361-byte NumPy reader gives 388,467 bytes with a compatible runtime.')
note('The 22 bytes describe computations on paid inputs. The recorded neural counts alone cost 311,564 bytes. The study recovers preprocessing relationships and preserves those measurements.')
small('Evidence   /   arrays/results/test.json. The verifier checks array bytes in their original memory order, then compares every reconstructed ZIP container with its input.')

start('06   /   Direct computation','A query that never constructs X',
      'The discovered factorization changes the order of an exact matrix calculation.')
P('A cross-product between the three design coordinates and the fifteen count bins can be evaluated by accumulating 72 group totals first. Associativity gives the identity below. Once the counts are grouped, every trial in a group uses the same design row.')
eq('Q = XᵀY = (MC)ᵀY = Cᵀ(MᵀY) = CᵀS',5,16)
tag('Figure 3   /   Scalar multiplications for 64 units')
bars([('Direct trial loop',3847545,slate),('Grouped loop',207360,sea)],spacing=25,offset=144)
cap('The grouped route uses 18.55 times fewer multiplications. Counting the 1,282,515 additions needed to form S, accumulation counts fall from 3,847,545 to 1,489,875. These are loop counts, not elapsed time.')
P('The independent reader takes Y, C and F from the archive. It uses integer indexing and exact sums, without materializing M or X for this query. Each binary64 design value is converted to a rational number with a power-of-two denominator. Scaling to a common denominator enables exact integer comparison. All 2,880 entries agree with a calculation on the original X and Y.')
head('Two controls isolate the assignment')
P('A consistent cyclic relabeling of the groups and codebook leaves X and the exact query unchanged for every unit. The 32 shuffles per unit preserve the label counts and all measurements while changing which trial belongs to which group. Every one of the 2,048 shuffles changed X and S. Of the shuffled design rows, 98.61% differed from the original. The corresponding share for summed cells was 89.34%.')
P('For n trials with fixed group counts, divide n! by the product of the group factorials to count the possible label sequences. Assume distinct codebook rows. Only one preserves the ordered design. An exact ranking test re-created all 85,501 labels from the counts and ranks. Those two payloads cost 65,181 bytes, before any new framing, compared with 65,652 for the original label stream.')
head('What repeated across sessions?')
P('Of 64 test units, 62 reuse a training codebook. Only two repeat a complete trial design. No observation array or grouped sum repeats. Restricting the test to 52 units from 46 sessions absent from training still gives 260 exact generated arrays totaling 2,263,272 bytes.')
small('Evidence   /   arrays/crosscheck.py, arrays/checks.json and arrays/margin.py. The count arrays in these files fit the selected arithmetic types. A larger population would require an overflow check or wider accumulators.')

start('07   /   Astronomical tables','Finding equations without column names',
      'Two M31 tables supply a more demanding case. Decimal rounding obscures the relationships between reported measurements.')
P('The catalogue contains 118 interstellar bubbles and 36 fields. The profile has 34 rows and 35 fields [9]. Starting from 70 and 20 rows respectively, the encoder tests arithmetic compositions on anonymous numeric columns. It learns scale from the median finite target-to-expression ratio and evaluates likely display formats at the character level.')
P('Each search round extends retained expressions by addition, subtraction, multiplication, division, square root and absolute value. Up to 20 candidates survive each of three expansion rounds. Compression estimates guide selection. A greedy acyclicity check admits expressions only when a valid decoding order remains. This search does not guarantee global optimality.')
table(['Rule type','Programs','Test tokens','Exact','Patched'],[
 ('Copy','14','230','214','16'),('Scale','8','282','248','34'),
 ('Composed arithmetic','10','378','260','118'),('All selected fields','32','890','722','168')],
 [184,84,92,72,78],hi=(3,),rh=22)
cap('A token is the complete original cell string. The 890 tokens include 18 missing-value markers. Among the 872 finite tokens, 704 were exact. Each modeled field uses restored parents from the same row.')
head('The price of exact output')
table(['Encoding','Both original tables','Suffixes with headers'],[
 ('Original text','68,639','28,755'),('Framed solid XZ','15,848','7,104'),
 ('Literal columns','14,532','6,656'),('Copy and scale allowed','12,508','5,892'),
 ('Composed programs','10,156','4,972'),('Composed, executable ZIP','11,376','6,192')],
 [216,140,154],hi=(4,),rh=20.5)
P('The last line includes the reader and ZIP framing. Every patch restores literal characters. Original headers, padding, file names and row order are preserved. Both original tables pass byte comparison.')
small('Evidence   /   astro/study.py and astro/results/results.json. Counts of 276,276 and 169,422 term proposals refer to the catalogue and profile searches. They include repeated algebraic forms.')

start('08   /   Interpreting residuals','Zero exact predictions, 48 correct matches',
      'A useful rule can fail one test of precision and pass another test of identity.')
P('One fitted expression estimates the energy injection rate from expansion velocity v, gas density n and expansion time t. It produced none of the 48 held-out strings exactly. Its median absolute fractional error was 1.91 parts per million. Removing that expression grew the two-table archive by 292 bytes because its predictions had preserved useful leading digits.')
eq('estimated rate = 3.7095762 × v² n / t',6,15)
tag('Figure 4   /   Correct row assignments from 48 unordered values')
bars([('Velocity alone',5,slate),('Density alone',1,slate),('Velocity² × density',3,slate),('Velocity² / time',3,slate),('Velocity² × density / time',48,blue)],spacing=19.5,offset=175)
cap('After scoring the point predictions, both the predictions and the true values were sorted and paired by rank. The unordered bag is supplied here. A common positive coefficient has no effect on the order.')
P('An independent interval check allowed each printed input and output to vary by half its last decimal place. Among 2,304 possible pairings, only the 48 correct ones survived. Nearest-value matching also achieved 48. The interval test gives a certificate of separation. It adds no extra matches on this sample.')
head('A different surprise in the radial profile')
P('Two counts, east E and west W, agree for 30 consecutive rows. The search used M + 2E for the total, with M the major-axis count. In the last four rows the errors were −45, −703, −1,020 and −1,125. Four other fields have the same error vector. It equals W − E in every row.')
P('Replacing the repeated residual by one shared correction turns the formula into M + E + W and reduces 20 edits to four. The best of 24 equivalent serializations costs 10,096 bytes. The best unchanged-formula ordering costs 10,144. This is an exploratory rewrite on all rows.')
small('Tests   /   astro/witness.py and astro/posthoc.py. The initial archive is 10,156 bytes. The fitted energy equation is compared with the documented unit conversion after the search.')


start('09   /   Exact interval search','One unknown value behind several reports',
      'A printed density of 0.101109 can represent a continuum of values. Can one value in that interval explain several columns at once?')
P('<b>Exploratory model.</b> After the string experiment and catalogue inspection, we search positive monomials. The fit uses the first 70 rows. The alphabet, number of latent inputs and exponent limits are modeling choices. For every printed number take its open half-unit rounding interval. A scientific exponent moves the decimal grid with it. Endpoints are excluded.')
P('Choose two columns x and y as exact printed centers and a third as an anchor for the hidden z. In row i, z must lie in the anchor interval. For each potential output j, choose an expression and a positive constant shared across rows.')
eq('output = k × xᵖ × yᑫ × zᵈ          p, q in {−3, …, 3}          d in {0, 1}',7,13.4)
head('Proposition 1   /   A finite feasibility test')
P('For a direct output with d = 0, divide its interval by the positive axis factor xᵖyᑫ. The resulting intervals for k must have a common point across all rows. For d = 1 the divided interval (L, U) instead bounds the product kz. Include the anchor as one more field with fixed scale 1.')
P('In one row the intervals (L<sub>j</sub> / k<sub>j</sub>, U<sub>j</sub> / k<sub>j</sub>) share a point exactly when every lower endpoint is smaller than every upper endpoint. Across all rows this gives strict ratio bounds.')
eq('k[j] / k[h]  <  B[j,h]  =  min over rows of U[j] / L[h]',8,14)
P('<b>Proof.</b> Multiplying bounds around a directed cycle cancels all scales, so the cycle product must exceed one. Conversely, if every simple cycle passes, replace each bound by the smallest product along a path between its endpoints. No cycle can tighten these paths. Starting with the unit anchor, each new scale has a lower and upper bound from the assigned scales. Path closure and strictness make the lower bound smaller. Choose a midpoint and repeat. Each row then admits a common z. All operations can use rational arithmetic.')
small('Implementation   /   astro/synthesis.py uses multiplicative path closure. astro/independent.py checks simple cycles directly. PROOFS.md gives the extension argument and open-interval conventions.')

start('10   /   Discrete identification','Six equations from an anonymous table',
      'The search has no column names or catalogue equations as inputs. It chooses which fields to use as axes, which field to refine and which outputs to explain.')
P('Of 36 columns, 17 contain at least three distinct positive numeric tokens and pass the positivity test throughout the prefix. Two are identical there. Merge them to obtain 16 groups. Each unordered pair of axes leaves 14 choices of anchor. Across 1,680 triples, the algorithm tests 98 exponent choices per candidate output and intersects the allowed coefficients.')
tag('Table 1   /   The only six-output structure at exponent bound three')
table(['Output after labels return','Selected expression','Fitted k, rounded'],[
 ('Major axis in pixels','k r','0.0555555205'),
 ('Expansion time','k r / v','0.5707038684'),
 ('Radial momentum','k r³ v z','2.64647757 × 10^37'),
 ('Supernova count, uncorrected','k r³ v² z','5.99999980 × 10^−9'),
 ('Supernova count, adopted','k r³ v² z','1.19999996 × 10^−8'),
 ('Energy injection rate','k v³ z / r','6.49999979')],[225,126,159],'llr',rh=22.5)
cap('The selected axes are radius r in parsecs and expansion velocity v in km/s. The anchor is ring density in cm⁻³. Each row may refine its density to z. Scales are field-specific. The executable stores binary64 coefficients.')
P('The independent test initially allows each output its own hidden value. This looser problem gives an upper bound on simultaneous matches. Only one triple can reach six. It has only one exponent tuple for each of those outputs. A common-value check then confirms all six with the fitted scales on every row, including the final 48.')
head('What does the test establish?')
P('The result identifies one discrete structure inside a specified class. The compatible scales and hidden densities need not be unique. The test reads the output intervals to determine which hidden values remain possible. It is a retrospective consistency result, not six exact point forecasts per row.')
note('The same numerical dependency appears in two forms. Substituting t proportional to r / v into the first energy estimate v²n / t yields the newly selected v³z / r, with z representing the refined density.')
small('Evidence   /   astro/results/scan.json and joint.json. The label interpretations and unit conventions come from the supplied catalogue documentation [9].')

start('11   /   Finite identification certificate','Three rows suffice. Every pair fails.',
      'For this fixed catalogue and search grammar, three is the smallest number of rows that singles out the reported six-output structure.')
P('<b>Proposition 2.</b> Fix the 16 field groups, positive scales, exact axes, rounding windows and exponent bound of three. Maximize the number of distinct compatible outputs. A structure specifies parents, target columns and exponent choices. It leaves numerical scales free.')
table(['Row','Object','Radius','Speed','Density','Time','Rate'],[
 ('16','CAND033','353.629','20.8987','0.140177','9.656937','23.517942'),
 ('18','CAND039','468.000','23.5000','0.216735','11.365507','39.066129'),
 ('19','CAND043','275.677','24.6232','0.258295','6.389500','90.920455')],[42,89,73,70,78,79,79],'llrrrrr',rh=23)
cap('Selected columns from the three-row witness. Row numbers count data rows from one. All 16 field groups were used in the certificate and were fixed before extracting the witness.')
head('Upper certificate from the three rows')
P('In the relaxed test, allow each output a separate latent value in the anchor interval. Of 1,680 triples, only one can explain six outputs. It admits one term per target. The full simultaneous solution shown on page 11 supplies a matching lower witness.')
table(['Compatible outputs','0','1','2','3','4','5','6'],[
 ('Triples, three rows','568','486','415','160','43','7','1'),
 ('Triples, 70 rows','583','487','407','166','30','6','1')],[158,51,51,51,51,51,48,49],rh=21)
head('Lower certificate from all smaller sets')
P('For each of the 6,903 pairs of rows, the verifier constructs a rival. A shared ratio of the two latent values must lie inside every divided output-ratio interval. The code chooses an interior ratio, constructs both latent values, fits a scale per output and rechecks every printed interval with rational arithmetic.')
P('In 6,336 pairs the rival adds an angular-size output. In 561 it changes the parents to radius, time and rate. Four pairs admit another size axis, and two admit an extra identifier column. These first successful witnesses cover every pair. A single row leaves all positive scales adjustable. This proves the minimum.')
small('Test   /   astro/minimum_rows.py. The selected rows were found retrospectively. The result concerns discrete identification conditional on fixed field groups. It does not estimate coefficients from only three rows.')

start('12   /   Sensitivity and representation','What changes when the grammar grows?',
      'Raising the exponent limit by one turns a single winning description into five.')
P('A numerical law may have several algebraically equivalent descriptions. Suppose a latent-dependent output h has true value w = k<sub>h</sub> x<super>a</super> y<super>b</super> z. Solving for z permits w to act as the new anchor. The other dependent fields keep the same relationship to one another.')
eq('k xᵖ yᑫ z  =  (k / k[h]) x^(p − a) y^(q − b) w',9,14)
P('The exponents translate by a common vector. The old anchor becomes an output with the reversed powers. In this catalogue the radius exponent ranges from −1 to 3. Re-expressing the outputs can require a fourth power even when every original term fits the smaller bound.')
tag('Figure 5   /   Maximum and ties in the shared-input search')
top=y
for idx,(bound,score,ties) in enumerate([(1,4,9),(2,4,9),(3,6,1),(4,6,5),(5,6,5)]):
    x=L+idx*102
    rect(x,top+1,96,81,light if idx!=2 else navy)
    fg=navy if idx!=2 else white
    label(x+48,top+17,f'Bound {bound}','AB',9.4,fg,'c')
    for j in range(ties):
        dot(x+48+(j-(ties-1)*.5)*8,top+35,3.1,blue if idx!=2 else cyan)
    label(x+48,top+55,f'{ties} winner'+('s' if ties!=1 else ''),'AB',10,fg,'c')
    label(x+48,top+70,f'{score} outputs','A',9.5,fg,'c')
y+=91
cap('Each dot denotes a tied discrete description with at least three latent-dependent outputs. At bounds four and five, all five winning exponent patterns are related by a change of anchor.')
head('A stress test with different rows')
P('For the eight-field subset, 32 deterministic resplits each fit 70 rows and reserve 48. The same discrete structure is uniquely identified in every fit. With prefix-derived midpoint scales, 1,529 of 1,536 held-out row appearances admit a joint value. Seven do not. These overlapping resplits measure sensitivity and are not independent replications.')
P('Shuffling the energy column within the 70-row prefix breaks every complete five-output model in 32 separate permutations. In the original order, the identified eight-field structure becomes unique at row 18. The wider 16-field problem needs row 19 to reject an additional size relation.')
small('Tests   /   astro/sensitivity.py, anchors.py and unique_prefix.py. The growth experiment keeps the same field screening and extends the allowed integer powers of both exact axes.')

start('13   /   A code for rounded measurements','One shared index replaces four corrections',
      'The receiver knows the printed density, yet several values inside its rounding interval can generate different reports.')
P('Given the axes, scales and displayed precision, each dependent output has the form round(a<sub>j</sub> z) in units of its last printed digit. With a positive slope, it changes only at half-integer crossings. Merge all crossings from all four outputs inside the density interval. Each open subinterval gives one possible tuple.')
tag('Figure 6   /   All joint choices for CAND001')
top=y
vals=[.1011085,.1011095]
s0=load('astro/results/scan.json')
win=next(s for s in s0['models'] if len(s['terms'])==6)
names=['Momentum','Uncorrected count','Adopted count','Energy rate']
from math import ceil,floor
xp=L+115; length=D-119
for idx,key in enumerate(['22','23','24','35']):
    p,q,d=win['terms'][key]
    slope=win['constants'][key]*374.4**p*8**q*10**(-39 if key=='22' else 6)
    pos=top+idx*21+9
    label(L,pos+3,names[idx],'A',9,ink)
    line(xp,pos,xp+length,pos,soft,1.3)
    for k in range(floor(vals[0]*slope+.5),ceil(vals[1]*slope-.5)):
        x=xp+length*((k+.5)/slope-vals[0])/1e-6
        line(x,pos-5,x,pos+5,blue,.9)
u=xp+length*.037882846;v=xp+length*.060817903
rect(u,top-2,v-u,83,sea)
label(xp,top+96,'0.1011085','A',8.9,grey)
label(xp+length,top+96,'0.1011095','A',8.9,grey,'r')
label(xp+length/2,top+96,'Density interval','AB',9,grey,'c')
y+=107
cap('Blue ticks mark changes in displayed fields. The green band is the compatible interval, approximately 0.101108538 to 0.101108561. It is cell 5 of 81 with numbering from zero.')
head('Proposition 3   /   Count the crossings')
P('With b<sub>j</sub> distinct levels for field j, the union has at most Σ(b<sub>j</sub> − 1) interior thresholds. Thus the number K of joint tuples is at most one plus that sum. Each crossing strictly increases at least one coordinate and decreases none. No tuple recurs. If thresholds coincide, count the shared crossing once.')
P('The first row has 12, 21, 41 and 10 levels. Treating them independently would allow 103,320 combinations. Only 81 occur in the common interval. Across the catalogue, K ranges from 63 to 7,417. For independent choices of a cell per row, the product of the 118 radices defines the admissible collection.')
eq('Joint index width = ceiling of Σ log₂ K = 1,021 bits = 128 stored bytes',10,13.2)
P('The encoder writes the mixed-radix rank. The decoder repeatedly divides by each radix and uses the indicated cell midpoint. This attains the conditional fixed-width minimum. The independent-field product would require 2,851 bits. Both figures condition on the transmitted axes, anchor, scales and format.')
small('Test   /   astro/joint.py. Every selected open interval and its digit are saved in results/joint.json. The archive pays three fill bits and stores the model separately.')


start('14   /   Computation on a shared coordinate','When a sum preserves every component',
      'Adding five reported integers generally destroys their identities. A common monotone input can make the addition reversible.')
P('<b>Proposition 4.</b> Fix positive slopes a<sub>j</sub> and a deterministic nondecreasing rounding convention. Let each digit count u<sub>j</sub> equal round(a<sub>j</sub> z). On the resulting set of possible tuples, the sum S of the digit counts determines the entire tuple.')
P('<b>Proof.</b> Take two distinct attainable tuples. Order their generating values. Every component of the second tuple is at least the corresponding component of the first, and at least one is larger. Therefore the second sum is strictly larger. The sum is injective on this ordered set. It need not attain every integer between its extremes.')
head('An inverse using only nearby thresholds')
P('Let A be the sum of the slopes and m the number of reports. Each rounding error is at most half a unit. Summing the errors bounds the hidden value. The decoder searches the following interval with an extra half-unit of padding at each end.')
eq('(S − m/2) / A    ≤    z    ≤    (S + m/2) / A',11,15)
P('Visit the cells cut out by the nearby half-integer crossings, evaluate their midpoints and return the tuple with the right sum. This implementation assumes a compatible open cell. A source that permits an isolated tie would also need to test the endpoints or encode an exception.')
tag('Worked example   /   first catalogue row')
table(['Reported field','Printed value','Integer in display units'],[
 ('Ring density','0.101109','101,109'),('Energy injection rate','0.898743','898,743'),
 ('Adopted count','4.075272','4,075,272'),('Uncorrected count','2.037636','2,037,636'),
 ('Radial momentum','1.123450 × 10^45','1,123,450'),
 ('Transmitted sum','Five integers','8,236,210')],[182,149,179],hi=(5,),rh=20)
P('The reader also receives radius, velocity, the momentum exponent and the learned program. These integers use different units. Their sum is an encoding device without physical units. Expansion time follows from the two axes.')
small('Test   /   astro/sum_channel.py verifies every row and 6,550 additional cell cases with small positive integer slopes. The 9,137-byte eight-column CSV extract is recovered from a 1,341-byte record.')

start('15   /   Total description length','The smallest correction can cost more',
      'Five equivalent coordinates make the same set of reports recoverable. Their storage costs differ.')
P('We encoded the eight-field extract under each anchor from page 13. The reader receives the original learned exponents and coefficients, then changes coordinates. For each row it receives the radius, velocity, chosen displayed anchor and momentum exponent. These fields and the header are compressed together after byte separation.')
table(['Chosen anchor','Base bytes','Index bits','Index bytes','Total bytes'],[
 ('Density','1,124','1,021','128','1,304'),('Energy rate','1,212','382','48','1,312'),
 ('Adopted count','1,244','128','16','1,312'),('Uncorrected count','1,232','258','33','1,317'),
 ('Momentum','1,184','468','59','1,295')],[159,89,80,91,91],hi=(4,),rh=22)
cap('All totals include 45 bytes of instructions and seven framing bytes including the anchor selector. The cheapest index is 16 bytes. Momentum pays 43 more index bytes and saves 60 in the base.')
head('Charge the decoder before choosing a deployment')
table(['Eight-field extract','Record','Executable ZIP'],[
 ('Solid XZ control','3,888','Installed reader'),('Documented parameter triples','1,538','2,481'),
 ('Learned sum method','1,341','2,503'),('Best learned anchor','1,295','2,389')],[230,115,165],hi=(3,),rh=21)
P('The best executable adds 890 bytes of deflated code and 204 ZIP bytes. The triple code uses the documented formulas with certified ten-digit inputs. All three readers give the same CSV digest.')
head('The full two-table case')
P('With six learned outputs in the original table, the remaining table archive costs 9,208 bytes. Add 70 instruction bytes, 128 index bytes and eight framing bytes for <b>9,414 bytes</b>. With its own reader and ZIP envelope it costs 11,865 bytes. For one delivery the earlier 11,376-byte executable wins. With a shared reader the learned joint archive saves 742 bytes per comparable archive.')
small('Tests   /   astro/rotate.py, triples.py, joint.py. The eight-column extraction is an alternate measurement of the catalogue. It is excluded from the 112-file total.')

start('16   /   A transfer failure','The diagonals did not survive rescaling',
      'A correction can explain the entire development image and still make the next archive larger.')
P('In each PGM transition mask the receiver gets the exact center row X and column Y. Over the 291 candidate expressions built from X, Y, the center value and arithmetic or extrema, the PAL square2 image selects max(X,Y). This misses 476 of 414,720 pixels. Each discrepancy is one gray level.')
tag('Figure 7   /   Residual locations after the maximum predictor')
# Plot data coordinates directly. The HD panel shows occupied bins on a 192 x 108 grid.
import numpy as np
def mask_plot(name,x,top,w,h):
    a=(ROOT/'fields/data'/name).read_bytes()
    k=a.index(b'255\n')+4
    cols,rows=map(int,a[:k].splitlines()[-2].split())
    b=np.frombuffer(a[k:],'u1').reshape(rows,cols)
    pred=np.maximum(b[rows//2],b[:,cols//2,None])
    rr,cc=np.where(pred!=b)
    rect(x,top,w,h,light)
    if name.startswith('PAL'):
        for i,j in zip(cc,rr):
            dot(x+w*(i+.5)/cols,top+h*(j+.5)/rows,.8,blue)
    else:
        bins=np.bincount((rr//10)*192+cc//10,minlength=20736).reshape(108,192)
        for j,i in zip(*np.where(bins)):
            rect(x+w*i/192,top+h*j/108,w/192+.1,h/108+.1,
                 [cyan,sea,blue,navy][min(3,int(bins[j,i])//9)])
    return len(rr)
t=y
mask_plot('PAL_square2.pgm',L,t,160,128)
mask_plot('HD_square2.pgm',L+212,t,298,128)
label(L,t+142,'PAL    /    476 pixels','AB',9.5,blue)
label(L+212,t+142,'HD    /    134,550 pixels','AB',9.5,blue)
y+=152
cap('PAL shows individual missed positions. HD shows occupied 10 × 10 pixel bins, darker for more errors. Panel sizes are normalized independently. The two plots show predictions before either correction rule.')
P('The search adds conditional branches. Using zero-based column i and row j, it takes Y where i + j = height − 1. It takes X in the top half where i + j = width − 1. Those branches remove all 476 misses and reduce the PAL record from 204 to 171 bytes. On HD square2 the same rule adds 554 errors and grows the record from 5,499 to 7,661 bytes.')
P('Across all seven HD masks, the base archive is 10,784 bytes and direct transfer costs 12,946. A separate calibration arm using roughly one pixel in sixteen rejects the added branches and returns to 10,784. All files remain exact because residuals are stored.')
P('A later search over products of reversible lag differences reduces HD to 7,913 bytes. The named Zenith 442 stream [6] is still smaller at 7,659, under different integrity framing. The delivery uses the new recurrence reader for its standard-library implementation.')
small('Evidence   /   fields/results/HD.json, PAL.json and HD_recurrence.json. The later search uses the complete files, with no additional holdout claim. Coordinates are scaled to fit each panel.')

start('17   /   Deployment','Every byte of the offline delivery',
      'A fresh directory, one executable ZIP and an installed Python runtime suffice to reproduce all 112 input files.')
table(['Collection','Files','Original bytes','Stream bytes'],[
 ('Array development','32','409,016','181,070'),('Array transfer','64','880,391','385,106'),
 ('Astronomy, joint method','2','68,639','9,414'),('PAL, lag reconstruction','7','2,891,918','2,549'),
 ('HD, lag reconstruction','7','14,515,592','7,913'),('Distinct inputs','112','18,765,556','586,052')],
 [222,57,110,121],hi=(5,),rh=21.5)
tag('Figure 8   /   Bytes delivered, including reader and notices')
t=y
g=load('release/ledger.json')
parts=[('Data streams',586052,navy),('Reader',5436,blue),('Notices',30114,sea),('ZIP framing',2278,red)]
x=L
for k,v,co in parts:
    w=D*v/g['total']
    rect(x,t,w,18,co)
    x+=w
for i,(k,v,co) in enumerate(parts):
    x=L+131*i
    rect(x,t+30,6,6,co);label(x+10,t+36,k,'A',9,grey)
    label(x+10,t+53,f'{v:,}','AB',11,ink)
y+=66
P('The executable measures <b>623,880 bytes</b>. The four components above sum to its physical file length. It includes a scalar implementation of the five array programs. Its code checks the transmitted expressions, rebuilds NumPy headers and ZIP structures, and checks each original NPZ digest. No training set or installed NumPy package is required to restore the files.')
P('A separate solid XZ stream of named, length-framed and hashed inputs costs 1,135,932 bytes, without charging XZ software. The executable is 45.08% smaller. The 30.08-fold raw ratio is dominated by selected graphics, which contribute 92.76% of original bytes. This mixed delivery includes developmental and exploratory cases.')
head('The receiver assumption changes the answer')
P('The reference interpreter and a declared standard-library inventory add 32,219,384 bytes. With those files, the cost rises to 32,843,264 bytes before OS libraries. This inventory is a sensitivity calculation, not a bootable distribution. The repository also carries original fixtures, code and this paper. They are separate research materials.')
small('Evidence   /   release/ledger.json and controls.json. Independent restoration passed on CPython 3.9.6 and 3.12.14. Compatible DEFLATE output is required. Disk allocation, time and energy are outside the file-length measure.')

start('18   /   Interpretation','Where the results can matter',
      'A useful system should remember which distinctions it can derive, which it must transmit and which a particular computation can ignore.')
head('Scientific archives and reproducible analyses')
P('The largest matched saving came from arrays that describe a trial design and summaries of the observations. A scientific archive could retain observations, a verified dependency plan and the exact software context required by its outputs. This would allow a later reader to regenerate tables as well as check that the published summaries follow from the preserved data.')
P('The energy-rate experiment suggests a separate audit. A collection may have lost its row correspondence while retaining its values. An interval test can reject impossible pairings and identify unique matches. If several matches survive, the ambiguity is evidence that must be passed on or resolved by another observation.')
head('Computations that use the shorter form')
P('The grouped product on page 7 is an exact example. Similar queries that sum a fixed feature against repeated group rows can use the same argument. Costs depend on the number of groups, the query and the arithmetic. A system should measure query latency, access patterns and peak memory before assuming that fewer multiplications yield a faster service.')
head('Three boundaries in the earlier Zenith work')
table(['Restricted problem','Rechecked finite result'],[
 ('Shuffled binary relation [2]','2,096,640 bytes to 16,204 under its family code'),
 ('Hidden permutation [3]','821 substitutions fit. At 822 the lower count is 7.56× capacity.'),
 ('UTF-8 syntax [4]','Ten bytes for a delimited record, eleven for the stream bound.')],[172,338],'ll',rh=23,f=9.45)
P('The supplied proofs exploit different restrictions. For the binary relation, a table of order M² bits admits an index of order M log M. Its attainable ratio diverges as M grows. For a fixed finite file and receiver, all stored choices still count. The present experiments provide no method for indefinitely shortening arbitrary files.')
note('The practical question for a new collection is whether any discovered plan beats the strongest available alternative after charging the receiver. The HD result shows why that comparison belongs in the design.')
small('Evidence   /   counts.py recomputes finite inequalities and index widths. It does not reproduce all earlier codecs. Earlier direct computation and context results appear in [1] and [7].')

start('19   /   Reproducibility and sources','How to check the findings')
P('Run from the repository root. The first command compares the restored directory with the original fixtures. The second reruns the searches, interval certificates, independent checks and optional Mesh III controls.')
code('python3 -B verify.py')
code('python3 -B verify.py --full --legacy')
P('Full replay used CPython 3.12.14, NumPy 2.3.5 and zlib 1.2.12 on macOS arm64. The legacy option needs Zstandard. The verification guide lists environment assumptions. The two synthetic Mesh III archives restore 19 files totaling 2,729,136 bytes from 1,087,823 bytes. Those controls are excluded from the main delivery.')
head('Sources in the research collection')
refs=[
 ('1','L. Voss. <i>Context dependent informational sufficiency</i> and <i>When context fails</i> (2026). Receiver context, verification and the cost of shared resources.'),
 ('2','L. Voss. <i>Unbounded lossless compression from hidden binary relations</i> (2026), pp. 2–6, 14. Restricted table family, labeling count and finite archive.'),
 ('3','Voss Research. <i>Zenith Lift. Recovering generating laws after arbitrary relabeling</i> (2026), pp. 6–9. Million-byte family with strides 1 through 30 and a 2,261-byte budget.'),
 ('4','L. Voss. <i>How much can every UTF-8 file shrink?</i> (2026), pp. 2–5, 11. Delimited and prefix-stream allocation models.'),
 ('5','Voss Research. <i>Zenith Mesh II</i> and <i>Zenith Mesh III</i> (2026). See Mesh II, p. 1, and Mesh III, pp. 3–10. The accompanying Mesh III archive supplies the two synthetic replays.'),
 ('6','Voss Research. <i>Zenith 442</i> (2026), pp. 10–11. Supplied spatial records, manifest and reader. The tested subset was selected for earlier compression performance.'),
 ('7','Voss Research. <i>The cost of repetition</i> (2026). Exact contraction of repeated computations, under a separate operation contract.'),
 ('8','V. Mante, D. Sussillo, K. V. Shenoy and W. T. Newsome. <i>Context-dependent computation by recurrent dynamics in prefrontal cortex.</i> Nature 503, 78–84 (2013). DOI 10.1038/nature12742. Prepared v2 and e8 selections in the supplied Neural Atlas bundle.'),
 ('9','F. Meng et al. <i>Supernova origin of galactic turbulence revealed by superbubbles.</i> Nature Astronomy (2026). DOI 10.1038/s41550-026-02981-9. Supplied Andromeda V2 tables and CATALOG.md.'),
 ('10','Kdenlive luma masks, PAL and HD. Attribution and GPL notices accompany the unchanged fixtures in fields/data. No endorsement is implied.')]
for key,s in refs:
    label(L,y+9,'['+key+']','AB',9,blue)
    P(s,10.45,12.7,5,'B',ink,24)
line(L,y+1,R,y+1);y+=10
small('Scope and disclosure   /   The bibliography records sources as identified in the supplied materials. No external literature search or priority review was performed. AI systems assisted with analysis, code, verification, figures and drafting. Data rights and transformations are detailed in SOURCES.md.')
finish()
c.save()

