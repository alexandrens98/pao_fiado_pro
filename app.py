from flask import Flask, request, redirect, url_for, flash, render_template_string, abort
import sqlite3
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'troque-esta-chave-antes-de-publicar'
DB = Path(__file__).with_name('padaria.db')

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def init_db():
    with conn() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS clientes(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, telefone TEXT DEFAULT '', criado_em TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS produtos(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, preco_centavos INTEGER NOT NULL CHECK(preco_centavos >= 0));
        CREATE TABLE IF NOT EXISTS movimentos(id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL REFERENCES clientes(id), tipo TEXT NOT NULL CHECK(tipo IN ('fiado','pagamento')), valor_centavos INTEGER NOT NULL CHECK(valor_centavos > 0), descricao TEXT NOT NULL DEFAULT '', criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        ''')

def centavos(valor):
    try:
        n = Decimal(str(valor).strip().replace('.', '').replace(',', '.'))
        if not n.is_finite() or n <= 0:
            raise ValueError
        cents = int((n * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        if cents <= 0 or cents > 10**12:
            raise ValueError
        return cents
    except (InvalidOperation, ValueError):
        raise ValueError('Informe um valor válido maior que zero, por exemplo 12,50.')

def reais(n):
    n = int(n or 0)
    sign = '-' if n < 0 else ''
    a, b = divmod(abs(n), 100)
    return f'{sign}R$ {a:,}'.replace(',', '.') + f',{b:02d}'

app.jinja_env.filters['reais'] = reais
BASE = '''<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Padaria Control</title><style>
:root{font-family:Arial,sans-serif;color:#302015;background:#f7f2ec}*{box-sizing:border-box}body{margin:0}h1,h2,h3,.brand{font-family:Georgia,serif}a{text-decoration:none;color:#7d482b}.sidebar{position:fixed;inset:0 auto 0 0;width:269px;background:#302219;color:#fff;padding:18px 17px;display:flex;flex-direction:column}.brand{font-weight:bold;font-size:18px;display:flex;align-items:center;gap:12px;margin-bottom:35px}.logo{background:#f6eee3;color:#784521;padding:13px;border-radius:16px}.brand small{display:block;font:10px Arial;letter-spacing:2px;color:#e7bb93;margin-top:4px}.navgroup{font-size:10px;letter-spacing:2px;color:#e9c6a5;font-weight:bold;margin:20px 12px 10px}.sidebar a{color:white;display:block;padding:15px 14px;border-radius:15px;margin:2px 0;font-weight:600;font-size:14px}.sidebar a:hover,.sidebar a.active{background:#f7f2ec;color:#512e19}.profile{margin-top:auto;border-top:1px solid #534037;padding:18px 10px;font-size:13px}.profile small{display:block;color:#e6c8ac;margin-top:5px}main{margin-left:269px;padding:36px clamp(18px,4vw,70px);max-width:1750px}.eyebrow{font-size:11px;letter-spacing:3px;color:#87543a}.top{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap;margin-bottom:28px}.top h1{font-size:40px;margin:4px 0}.muted{color:#966b54;font-size:13px}.actions{display:flex;gap:8px;flex-wrap:wrap}.btn,button{border:1px solid #dfcfc2;background:#fff;color:#3d2417;border-radius:12px;padding:12px 18px;cursor:pointer;font-weight:bold;font-size:13px}.btn.primary,button{background:#814a2b;color:#fff;border-color:#814a2b}.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}.card,section{background:white;border:1px solid #e9dfd5;border-radius:17px;padding:20px;box-shadow:0 2px 2px #00000005;margin-bottom:17px}.card .label{font-size:14px;color:#8e5b41}.card strong{font-family:Georgia,serif;font-size:26px;display:block;margin:30px 0 6px}.card small{color:#a36c51}.charts{display:grid;grid-template-columns:1fr 1fr;gap:16px}.chart{height:235px;display:flex;align-items:end;gap:9px;padding:20px 4px 8px;border-bottom:1px solid #eee6df;background:repeating-linear-gradient(to top,transparent 0,transparent 46px,#f1ebe5 47px,#f1ebe5 48px)}.barwrap{flex:1;display:flex;align-items:center;justify-content:end;flex-direction:column;height:100%;font-size:11px;color:#9b705b;gap:5px}.bar{width:min(38px,70%);background:#ab7856;border-radius:5px 5px 0 0;min-height:2px}.bar.green{background:#39765d}section h2{font-size:20px;margin:0 0 12px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:520px}td,th{padding:14px;border-bottom:1px solid #f0e7df;text-align:left;font-size:14px}th{color:#80543c}label{display:block;margin:13px 0 6px;font-weight:600}input,select{width:100%;border:1px solid #ddcec1;border-radius:10px;padding:12px;font:inherit}.alert{background:#fff1dc;padding:14px;border-radius:10px;margin-bottom:15px}.empty{text-align:center;padding:55px 10px;color:#95684f}.empty b{display:block;color:#2f1b0f;font:20px Georgia;margin-bottom:8px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px}@media(max-width:1050px){.cards{grid-template-columns:repeat(2,1fr)}.charts{grid-template-columns:1fr}}@media(max-width:700px){.sidebar{position:static;width:auto;padding:12px}.brand{margin-bottom:8px}.navgroup,.profile{display:none}.sidebar nav{display:flex;flex-wrap:wrap;gap:4px}.sidebar a{padding:10px}main{margin:0;padding:18px}.cards{grid-template-columns:1fr 1fr}.top h1{font-size:32px}}@media(max-width:420px){.cards{grid-template-columns:1fr}}
</style></head><body><aside class="sidebar"><div class="brand"><span class="logo">♧</span><div>Padaria Control<small>GESTÃO DE FIADO</small></div></div><nav><div class="navgroup">VISÃO GERAL</div><a href="{{ url_for('inicio') }}" class="{{ 'active' if request.endpoint=='inicio' else '' }}">▦ &nbsp; Dashboard</a><div class="navgroup">MOVIMENTAÇÃO</div><a href="{{ url_for('clientes') }}" class="{{ 'active' if request.endpoint=='clientes' else '' }}">♙ &nbsp; Clientes</a><a href="{{ url_for('movimentos') }}">▣ &nbsp; Compras e pagamentos</a><a href="{{ url_for('produtos') }}">▤ &nbsp; Produtos</a><div class="navgroup">ANÁLISE</div><a href="{{ url_for('relatorios') }}">▥ &nbsp; Relatórios</a></nav><div class="profile">Padaria Control<small>Versão local • SQLite</small></div></aside><main>{% with mensagens=get_flashed_messages() %}{% for m in mensagens %}<div class="alert">{{ m }}</div>{% endfor %}{% endwith %}{{ corpo|safe }}</main></body></html>'''

def page(tpl, **ctx):
    from flask import render_template
    body = render_template_string(tpl, **ctx)
    return render_template_string(BASE, corpo=body)

@app.get('/')
def inicio():
    from datetime import date
    from calendar import monthrange
    hoje=date.today()
    meses=[]
    for i in range(5,-1,-1):
        ano=hoje.year+(hoje.month-1-i)//12
        mes=(hoje.month-1-i)%12+1
        meses.append((ano,mes))
    with conn() as c:
        total_clientes=c.execute('SELECT COUNT(*) FROM clientes').fetchone()[0]
        dados=c.execute("SELECT COALESCE(SUM(CASE WHEN tipo='fiado' THEN valor_centavos ELSE 0 END),0) fiados, COALESCE(SUM(CASE WHEN tipo='pagamento' THEN valor_centavos ELSE 0 END),0) pagos FROM movimentos").fetchone()
        ranking=c.execute("SELECT c.id,c.nome,COALESCE(SUM(CASE WHEN m.tipo='fiado' THEN m.valor_centavos ELSE -m.valor_centavos END),0) saldo FROM clientes c LEFT JOIN movimentos m ON m.cliente_id=c.id GROUP BY c.id HAVING saldo>0 ORDER BY saldo DESC LIMIT 10").fetchall()
        historico=c.execute("SELECT substr(criado_em,1,7) mes,tipo,SUM(valor_centavos) valor,COUNT(*) qtd FROM movimentos GROUP BY mes,tipo").fetchall()
        novos=c.execute("SELECT COUNT(*) FROM clientes WHERE substr(criado_em,1,7)=?",(hoje.strftime('%Y-%m'),)).fetchone()[0]
    mapa={(r['mes'],r['tipo']):(r['valor'],r['qtd']) for r in historico}
    nomes=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez']
    series=[]
    for tipo in ('fiado','pagamento'):
        vals=[mapa.get((f'{a:04d}-{m:02d}',tipo),(0,0))[0] for a,m in meses]
        teto=max(vals+[1])
        series.append([{'mes':nomes[m-1],'valor':v,'altura':max(2,round(v/teto*92)) if v else 2} for (a,m),v in zip(meses,vals)])
    mesatual=hoje.strftime('%Y-%m')
    fiado_mes,compras=mapa.get((mesatual,'fiado'),(0,0))
    pago_mes,pagamentos=mapa.get((mesatual,'pagamento'),(0,0))
    return page('''<div class="top"><div><span class="eyebrow">PAINEL</span><h1>Visão geral</h1><span class="muted">{{ data }}</span></div><div class="actions"><a class="btn" href="{{ url_for('movimentos') }}">＋ Novo pagamento</a><a class="btn primary" href="{{ url_for('movimentos') }}">＋ Nova compra</a></div></div><div class="cards"><div class="card"><span class="label">Clientes cadastrados</span><strong>{{ qtd }}</strong><small>{{ novos }} novo(s) neste mês</small></div><div class="card"><span class="label">Vendido no fiado (mês)</span><strong>{{ fiado|reais }}</strong><small>{{ compras }} compra(s) registrada(s)</small></div><div class="card"><span class="label">Recebido no mês</span><strong>{{ pago|reais }}</strong><small>{{ pagamentos }} pagamento(s) registrado(s)</small></div><div class="card"><span class="label">Pendente a receber</span><strong>{{ (d.fiados-d.pagos)|reais }}</strong><small>Saldo de todos os clientes</small></div></div><div class="charts"><section><h2>Vendas no fiado</h2><span class="muted">últimos 6 meses</span><div class="chart">{% for b in vendas %}<div class="barwrap"><div class="bar" style="height:{{ b.altura }}%" title="{{ b.valor|reais }}"></div>{{ b.mes }}</div>{% endfor %}</div></section><section><h2>Pagamentos recebidos</h2><span class="muted">últimos 6 meses</span><div class="chart">{% for b in recebidos %}<div class="barwrap"><div class="bar green" style="height:{{ b.altura }}%" title="{{ b.valor|reais }}"></div>{{ b.mes }}</div>{% endfor %}</div></section></div><section><h2>Clientes com maiores dívidas</h2><p class="muted">Saldo devedor em aberto</p>{% if ranking %}<div class="scroll"><table><tr><th>Cliente</th><th>Saldo</th><th>Detalhes</th></tr>{% for r in ranking %}<tr><td>{{ r.nome }}</td><td>{{ r.saldo|reais }}</td><td><a href="{{ url_for('cliente_detalhe',cliente_id=r.id) }}">Ver histórico →</a></td></tr>{% endfor %}</table></div>{% else %}<div class="empty"><b>Nenhuma dívida em aberto</b>Todos os clientes estão com o fiado em dia.</div>{% endif %}</section>''',data=hoje.strftime('%d/%m/%Y'),qtd=total_clientes,novos=novos,d=dados,ranking=ranking,fiado=fiado_mes,compras=compras,pago=pago_mes,pagamentos=pagamentos,vendas=series[0],recebidos=series[1])

@app.get('/relatorios')
def relatorios():
    with conn() as c:
        rows=c.execute("SELECT c.nome,COALESCE(SUM(CASE WHEN m.tipo='fiado' THEN m.valor_centavos ELSE -m.valor_centavos END),0) saldo FROM clientes c LEFT JOIN movimentos m ON c.id=m.cliente_id GROUP BY c.id ORDER BY saldo DESC").fetchall()
    return page('''<div class="top"><div><span class="eyebrow">ANÁLISE</span><h1>Relatórios</h1></div></div><section><h2>Saldo por cliente</h2><div class="scroll"><table><tr><th>Cliente</th><th>Saldo</th></tr>{% for r in rows %}<tr><td>{{ r.nome }}</td><td>{{ r.saldo|reais }}</td></tr>{% else %}<tr><td colspan="2">Sem clientes.</td></tr>{% endfor %}</table></div></section>''',rows=rows)

@app.route('/clientes',methods=['GET','POST'])
def clientes():
    if request.method == 'POST':
        nome = request.form.get('nome','').strip()[:120]
        telefone = request.form.get('telefone','').strip()[:40]
        if not nome: flash('Informe o nome do cliente.')
        else:
            with conn() as c: c.execute('INSERT INTO clientes(nome,telefone) VALUES(?,?)',(nome,telefone))
            flash('Cliente cadastrado.')
        return redirect(url_for('clientes'))
    with conn() as c: rows=c.execute('SELECT * FROM clientes ORDER BY nome').fetchall()
    return page('''<section><h2>Novo cliente</h2><form method="post"><label>Nome</label><input name="nome" maxlength="120" required><label>Telefone</label><input name="telefone" maxlength="40"><button>Cadastrar cliente</button></form></section><section><h2>Clientes</h2><div class="scroll"><table><tr><th>Nome</th><th>Telefone</th><th>Histórico</th></tr>{% for r in rows %}<tr><td>{{ r.nome }}</td><td>{{ r.telefone }}</td><td><a href="{{ url_for('cliente_detalhe',cliente_id=r.id) }}">Abrir</a></td></tr>{% else %}<tr><td colspan="3">Nenhum cliente cadastrado.</td></tr>{% endfor %}</table></div></section>''',rows=rows)

@app.route('/produtos',methods=['GET','POST'])
def produtos():
    if request.method=='POST':
        nome=request.form.get('nome','').strip()[:120]
        try:
            if not nome: raise ValueError('Informe o nome do produto.')
            preco=centavos(request.form.get('preco',''))
            with conn() as c: c.execute('INSERT INTO produtos(nome,preco_centavos) VALUES(?,?)',(nome,preco))
            flash('Produto cadastrado.')
        except ValueError as e: flash(str(e))
        return redirect(url_for('produtos'))
    with conn() as c: rows=c.execute('SELECT * FROM produtos ORDER BY nome').fetchall()
    return page('''<section><h2>Novo produto</h2><form method="post"><label>Nome</label><input name="nome" required><label>Preço (ex.: 5,50)</label><input name="preco" inputmode="decimal" required><button>Cadastrar produto</button></form></section><section><h2>Produtos</h2><div class="scroll"><table><tr><th>Produto</th><th>Preço</th></tr>{% for r in rows %}<tr><td>{{ r.nome }}</td><td>{{ r.preco_centavos|reais }}</td></tr>{% else %}<tr><td colspan="2">Nenhum produto cadastrado.</td></tr>{% endfor %}</table></div><p class="muted">O catálogo é uma referência. Registre o valor total da compra na tela Fiados e pagamentos.</p></section>''',rows=rows)

@app.route('/movimentos',methods=['GET','POST'])
def movimentos():
    if request.method=='POST':
        try:
            cliente_id=int(request.form.get('cliente_id','0'))
            tipo=request.form.get('tipo','')
            if tipo not in ('fiado','pagamento'): raise ValueError('Tipo inválido.')
            valor=centavos(request.form.get('valor',''))
            descricao=request.form.get('descricao','').strip()[:250]
            with conn() as c:
                cliente=c.execute('SELECT id FROM clientes WHERE id=?',(cliente_id,)).fetchone()
                if not cliente: raise ValueError('Selecione um cliente válido.')
                saldo=c.execute("SELECT COALESCE(SUM(CASE WHEN tipo='fiado' THEN valor_centavos ELSE -valor_centavos END),0) FROM movimentos WHERE cliente_id=?",(cliente_id,)).fetchone()[0]
                if tipo=='pagamento' and valor>saldo: raise ValueError('Pagamento maior que o saldo devedor.')
                c.execute('INSERT INTO movimentos(cliente_id,tipo,valor_centavos,descricao) VALUES(?,?,?,?)',(cliente_id,tipo,valor,descricao))
            flash('Movimentação registrada.')
        except (ValueError,TypeError) as e: flash(str(e))
        return redirect(url_for('movimentos'))
    with conn() as c:
        clientes=c.execute('SELECT id,nome FROM clientes ORDER BY nome').fetchall()
        rows=c.execute('SELECT m.*,c.nome FROM movimentos m JOIN clientes c ON c.id=m.cliente_id ORDER BY m.id DESC LIMIT 100').fetchall()
    return page('''<section><h2>Registrar fiado ou pagamento</h2><form method="post"><label>Cliente</label><select name="cliente_id" required>{% for c in clientes %}<option value="{{ c.id }}">{{ c.nome }}</option>{% endfor %}</select><label>Tipo</label><select name="tipo"><option value="fiado">Compra fiada</option><option value="pagamento">Pagamento recebido</option></select><label>Valor total (ex.: 25,90)</label><input name="valor" inputmode="decimal" required><label>Descrição</label><input name="descricao" maxlength="250" placeholder="Ex.: 2 pães e 1 leite"><button {% if not clientes %}disabled{% endif %}>Registrar</button></form></section><section><h2>Últimas movimentações</h2><div class="scroll"><table><tr><th>Data</th><th>Cliente</th><th>Tipo</th><th>Valor</th><th>Descrição</th></tr>{% for r in rows %}<tr><td>{{ r.criado_em }}</td><td>{{ r.nome }}</td><td>{{ 'Fiado' if r.tipo=='fiado' else 'Pagamento' }}</td><td>{{ r.valor_centavos|reais }}</td><td>{{ r.descricao }}</td></tr>{% else %}<tr><td colspan="5">Nenhuma movimentação.</td></tr>{% endfor %}</table></div></section>''',clientes=clientes,rows=rows)

@app.get('/cliente/<int:cliente_id>')
def cliente_detalhe(cliente_id):
    with conn() as c:
        cliente=c.execute('SELECT * FROM clientes WHERE id=?',(cliente_id,)).fetchone()
        if not cliente: abort(404)
        rows=c.execute('SELECT * FROM movimentos WHERE cliente_id=? ORDER BY id DESC',(cliente_id,)).fetchall()
    saldo=sum(r['valor_centavos'] if r['tipo']=='fiado' else -r['valor_centavos'] for r in rows)
    return page('''<section><h2>{{ cliente.nome }}</h2><p>Telefone: {{ cliente.telefone or 'Não informado' }}</p><h3>Saldo devedor: {{ saldo|reais }}</h3><a class="btn" href="{{ url_for('movimentos') }}">Registrar movimentação</a></section><section><h2>Histórico</h2><div class="scroll"><table><tr><th>Data</th><th>Tipo</th><th>Valor</th><th>Descrição</th></tr>{% for r in rows %}<tr><td>{{ r.criado_em }}</td><td>{{ 'Fiado' if r.tipo=='fiado' else 'Pagamento' }}</td><td>{{ r.valor_centavos|reais }}</td><td>{{ r.descricao }}</td></tr>{% else %}<tr><td colspan="4">Sem movimentações.</td></tr>{% endfor %}</table></div></section>''',cliente=cliente,rows=rows,saldo=saldo)

if __name__=='__main__':
    init_db()
    app.run(host='127.0.0.1',port=5000,debug=False)
