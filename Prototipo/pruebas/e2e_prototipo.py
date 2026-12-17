"""Pruebas de extremo a extremo del prototipo de SIGESN (Playwright).
Recorren los flujos de todos los roles en un navegador real y comprueban las reglas de negocio,
los mensajes de error, la persistencia de los datos y la adaptación a distintos tamaños de pantalla.
Uso, desde la carpeta Prototipo:
    python3 -m pip install playwright && python3 -m playwright install chromium
    python3 pruebas/e2e_prototipo.py
Para usar Chrome en lugar del Chromium de Playwright: CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
Las capturas se guardan en pruebas/screenshots/.
"""
import os, pathlib
BASE = pathlib.Path(__file__).resolve().parent
SHOTS = BASE / 'screenshots'; SHOTS.mkdir(exist_ok=True)
EXE = {'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}
import asyncio, json
from playwright.async_api import async_playwright
URL=(BASE.parent/'SIGESN_prototipo.html').as_uri()
errs=[]; log=[]
def ok(c,m): log.append(('✔' if c else '✘')+' '+m)
async def cnt(pg,sel): return await pg.locator(sel).count()

async def demo(pg, label):
    await pg.click('#demo-btn'); await pg.click(f'#demo >> text={label}')

async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(**EXE, args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1366,'height':860}, accept_downloads=True)
    pg=await ctx.new_page()
    await pg.route('**/fonts.*/**', lambda r: r.abort())
    pg.on('pageerror', lambda e: errs.append('pageerror: '+str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type=='error' and 'font' not in m.text.lower() and 'ERR_FAILED' not in m.text else None)
    await pg.goto(URL); await pg.evaluate("localStorage.clear()"); await pg.reload()
    ok(await pg.locator('h1').first.inner_text()=='Bienvenido a Sevilla','portada')
    await pg.screenshot(path=str(SHOTS/f'v2_01_home.png'))

    # --- Tomás sin ESNCard: REGN-015 ---
    await demo(pg,'Tomás')
    await pg.click('nav.main >> text=Actividades'); await pg.click('.act:has-text("Granada")')
    ok(await cnt(pg,'text=necesitas una ESNCard en estado')==1,'REGN-015: bloqueo sin ESNCard')
    await pg.screenshot(path=str(SHOTS/f'v2_02_regn015.png'))
    await pg.click('text=Ir a Mi ESNCard'); await pg.click('text=Solicitar ESNCard')
    ok(await cnt(pg,'.gw-head')==1,'pasarela externa (RQIS-001)')
    # error de tarjeta
    await pg.fill('input[name=num]','1234'); await pg.click('button:has-text("Pagar 10")')
    ok(await cnt(pg,'text=debe tener 16 cifras')==1,'RQNF-006: error de tarjeta comprensible')
    await pg.fill('input[name=num]','4000 1234 5678 9010'); await pg.click('button:has-text("Pagar 10")')
    ok(await cnt(pg,'text=Pago completado')==1,'pago de la ESNCard')
    await pg.click('text=Ver mi ESNCard'); ok(await cnt(pg,'text=Pago recibido')==1,'ESNCard pagada')
    # coordinadora emite
    await demo(pg,'Coordinadora')
    ok(await cnt(pg,'.li:has-text("Tomás") >> text=Emitir')==1,'Tomás en la lista de emisión')
    await pg.click('.li:has-text("Tomás") >> text=Emitir')
    ok(await cnt(pg,'.li:has-text("Tomás")')==0,'ESNCard emitida')
    # Tomás ya puede inscribirse
    await demo(pg,'Tomás'); ok(await cnt(pg,'.pill:has-text("Emitida")')>=1,'ESNCard emitida visible')
    await pg.click('nav.main >> text=Actividades'); await pg.click('.act:has-text("Granada")')
    ok(await cnt(pg,'text=Inscribirse y pagar')==1,'Tomás ya puede inscribirse')

    # --- Anna con ESNCard ---
    await demo(pg,'Anna')
    await pg.click('nav.main >> text=Actividades')
    await pg.click('button.chip:has-text("Viaje")'); ok(await cnt(pg,'.act')==2,'filtro de viajes')
    await pg.click('button.chip:has-text("Todas")')
    await pg.click('.act:has-text("paella")'); ok(await cnt(pg,'text=No quedan plazas')==1,'REGN-003')
    await pg.click('text=← Volver'); await pg.click('.act:has-text("Ruta de tapas")'); ok(await cnt(pg,'text=Las inscripciones están cerradas')==1,'REGN-007: actividad en curso cerrada')
    await pg.click('text=← Volver'); await pg.click('.act:has-text("Granada")'); await pg.click('text=Inscribirse y pagar')
    await pg.click('.gw-body button.chip:has-text("Bizum")'); await pg.fill('input[name=tel]','12'); await pg.click('button:has-text("Pagar 35")')
    ok(await cnt(pg,'text=móvil español de 9 cifras')==1,'error de Bizum')
    await pg.fill('input[name=tel]','612345678'); await pg.click('button:has-text("Pagar 35")')
    ok(await cnt(pg,'text=Pago completado')==1,'pago de la inscripción')
    await pg.click('text=Ver mis actividades')
    ok(await cnt(pg,'tr:has-text("Granada") >> text=Confirmada')==1,'inscripción confirmada')
    await pg.click('tr:has-text("Granada") >> text=Cancelar'); ok(await cnt(pg,'text=se te reembolsarán')==1,'REGN-002')
    await pg.click('.modal >> text=Confirmar'); ok(await cnt(pg,'tr:has-text("Granada") >> text=Reembolsado')==1,'inscripción reembolsada')
    await pg.click('tr:has-text("Pícnic") >> text=Valorar'); await pg.click('text=Publicar valoración'); ok(await cnt(pg,'text=Elige una puntuación')==1,'error sin estrellas')
    await pg.click('#stars span[data-v="4"]'); await pg.click('text=Publicar valoración'); ok(await cnt(pg,'tr:has-text("Pícnic") >> text=Valorar')==0,'REGN-009')
    await pg.click('nav.main >> text=Actividades'); await pg.click('.act:has-text("fútbol")'); await pg.click('text=Inscribirse gratis')
    ok(await cnt(pg,'tr:has-text("fútbol") >> text=Confirmada')==1,'REGN-006')
    # aforo agotado durante el pago
    await pg.click('nav.main >> text=Actividades'); await pg.click('.act:has-text("Tour Triana")'); await pg.click('text=Inscribirse y pagar')
    await pg.evaluate("for(let k=0;k<20;k++) S.insc.push({id:'X'+k,userId:null,nombre:'X',pais:'X',actId:'A1',fecha:new Date().toISOString(),estado:'CONFIRMADA'}); save();")
    await pg.click('button:has-text("Pagar 10")'); ok(await cnt(pg,'text=Plazas agotadas')==1,'aforo agotado durante el pago')
    # perfil y buddy
    await pg.click('nav.main >> text=Mi ESNCard'); ok(await cnt(pg,'text=Carmen López')==1,'buddy visible en el perfil')
    # bot
    await pg.click('#neso-btn'); await pg.click('.nq button:has-text("Próximos viajes")'); ok(await cnt(pg,'#nb >> text=Viaje a Granada')>=1,'el bot responde sobre viajes')
    for q in ['blablabla qwerty','xyz zzz']:
      await pg.fill('.nf input',q); await pg.press('.nf input','Enter')
    ok(await cnt(pg,'#nb >> text=derivado al equipo')==1,'REGN-014')
    await pg.click('[data-act=nesoclose]')
    # inglés
    await pg.click('.lang button:has-text("EN")'); ok(await cnt(pg,'nav.main >> text=My activities')==1,'cambio a inglés en un clic (RQNF-005)')
    await pg.screenshot(path=str(SHOTS/f'v2_03_en.png')); await pg.click('.lang button:has-text("ES")')

    # --- Coordinadora ---
    await demo(pg,'Coordinadora')
    ok(await pg.evaluate("getComputedStyle(document.getElementById('neso-btn')).display")=='none','chat oculto a los voluntarios')
    await pg.click('tr:has-text("Pícnic") >> text=Inscritos'); ok(await cnt(pg,'.modal tr')>20,'listado de inscritos')
    first=pg.locator('.modal input[data-act=att]').first
    was=await first.is_checked(); await first.click(); ok(await first.is_checked()!=was,'registrar asistencia')
    async with pg.expect_download() as dl: await pg.click('.modal >> text=Exportar JSON')
    d=await dl.value; path=await d.path(); data=json.load(open(path)); ok(len(data['inscritos'])>20 and d.suggested_filename=='inscritos_A7.json','RQNF-015: exportar inscritos en JSON')
    await pg.click('.modal >> text=Cerrar')
    # valoraciones (coordinador)
    ok(await cnt(pg,'tr:has-text("Pícnic") >> text=★')==1,'media de valoraciones en la tabla')
    await pg.click('tr:has-text("Pícnic") >> button:has-text("Valoraciones")')
    ok(await cnt(pg,'.modal .li')>=9 and await cnt(pg,'.modal >> text=Bien organizado')==1,'valoraciones con comentarios')
    await pg.screenshot(path=str(SHOTS/f'v3_ratings.png')); await pg.click('.modal >> text=Cerrar')
    # nueva actividad
    await pg.click('text=+ Nueva actividad'); await pg.click('button:has-text("Publicar actividad")')
    ok(await cnt(pg,'text=Rellena los campos marcados')==1 and await cnt(pg,'.inp.bad')>=5,'nueva actividad: errores')
    await pg.fill('input[name=nombre]','Visita a Itálica'); await pg.select_option('select[name=tipo]','TOUR'); await pg.fill('input[name=fecha]','2030-03-14T10:00')
    await pg.fill('input[name=lugar]','Plaza de Armas'); await pg.fill('input[name=duracion]','5'); await pg.fill('input[name=precio]','-3'); await pg.fill('input[name=aforo]','40')
    await pg.click('button:has-text("Publicar actividad")'); ok(await cnt(pg,'text=no puede ser negativo')==1,'nueva actividad: precio negativo')
    await pg.fill('input[name=precio]','7'); await pg.screenshot(path=str(SHOTS/f'v3_newact.png')); await pg.click('button:has-text("Publicar actividad")')
    ok(await cnt(pg,'tr:has-text("Visita a Itálica")')==1,'nueva actividad en el panel')
    await pg.click('nav.main >> text=Actividades'); ok(await cnt(pg,'.act:has-text("Visita a Itálica")')==1,'nueva actividad en el catálogo')
    await pg.click('nav.main >> text=Panel de gestión')
    await pg.click('tr:has-text("Fiesta de fin de mes") >> text=Cancelar'); await pg.click('.modal >> text=Cancelar actividad')
    ok(await cnt(pg,'tr:has-text("Fiesta de fin de mes") >> text=Cancelada')==1,'REGN-008')
    # buddy
    await pg.click('.side >> text=Buddy system')
    await pg.select_option('select[name=est]','u2'); await pg.select_option('select[name=bud]','B1'); await pg.click('form[data-form=buddy] button[type=submit]')
    ok(await cnt(pg,'text=máximo permitido')==1,'REGN-012: buddy completo')
    await pg.select_option('select[name=est]','u2'); await pg.select_option('select[name=bud]','B3'); await pg.click('button:has-text("Asignar")')
    ok(await cnt(pg,'.tag:has-text("Tomás")')==1,'buddy asignado')
    await pg.select_option('select[name=est]','u7'); ok(await cnt(pg,'select[name=bud] option:has-text("sin idioma en común")')==1,'etiqueta sin idioma común')
    await pg.select_option('select[name=bud]','B3'); await pg.click('form[data-form=buddy] button[type=submit]')
    ok(await cnt(pg,'text=no hablan ningún idioma en común')==1,'REGN-016: idioma común obligatorio')
    await pg.select_option('select[name=bud]','B2'); await pg.click('form[data-form=buddy] button[type=submit]')
    ok(await cnt(pg,'.tag:has-text("Aiko")')==1,'buddy con idioma común asignado')
    # alta de buddy
    await pg.click('button:has-text("Dar de alta como buddy")'); ok(await cnt(pg,'form[data-form=newbuddy] .inp.bad')>=4,'nuevo buddy: errores')
    await pg.fill('form[data-form=newbuddy] input[name=nombre]','Nuria Sánchez'); await pg.fill('form[data-form=newbuddy] input[name=email]','nuria@demo.es')
    await pg.fill('form[data-form=newbuddy] input[name=telefono]','600 200 300'); await pg.fill('form[data-form=newbuddy] input[name=edad]','21')
    await pg.fill('form[data-form=newbuddy] input[name=documento]','1234A'); await pg.check('form[data-form=newbuddy] input[value="Japonés"]')
    await pg.click('button:has-text("Dar de alta como buddy")'); ok(await cnt(pg,'text=El DNI/NIE no tiene un formato válido')==1,'DNI con formato incorrecto')
    await pg.fill('form[data-form=newbuddy] input[name=documento]','12345678Z'); await pg.click('button:has-text("Dar de alta como buddy")')
    ok(await cnt(pg,'text=Ya existe una persona registrada con ese DNI')==1,'DNI duplicado (Lucía tiene 12345678Z)')
    await pg.fill('form[data-form=newbuddy] input[name=documento]','87654321A'); await pg.click('button:has-text("Dar de alta como buddy")')
    ok(await cnt(pg,'.li:has-text("Nuria Sánchez")')==1,'nuevo buddy creado con un DNI inventado (sin comprobar la letra)')
    est=await pg.evaluate("[...document.querySelectorAll('select[name=est] option')].map(o=>o.value).filter(Boolean)[0]")
    await pg.select_option('select[name=est]',est); ok(await cnt(pg,'select[name=bud] option:has-text("Nuria Sánchez · 0/3")')==1,'nuevo buddy asignable')
    ok(await cnt(pg,'.li:has-text("Nuria Sánchez") >> text=Dar de baja')==1,'buddy sin estudiantes: botón de baja')
    await pg.click('.li:has-text("Nuria Sánchez") >> text=Dar de baja'); await pg.click('.modal button:has-text("Dar de baja")')
    ok(await cnt(pg,'.li:has-text("Nuria Sánchez")')==0,'buddy dado de baja')
    ok(await cnt(pg,'.li:has-text("Carmen López") >> text=Dar de baja')==0,'buddy con estudiantes: sin baja')
    await pg.screenshot(path=str(SHOTS/f'v2_04_buddy.png'))
    # subida de factura: archivo conservado al cambiar de actividad, duplicado y límite de 10 MB
    await pg.click('.side >> text=Subir factura')
    await pg.set_input_files('input[name=pdf]',{'name':'autocar.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4'})
    await pg.select_option('select[name=act]','A2'); ok(await cnt(pg,'text=autocar.pdf')==1,'el archivo se conserva al cambiar de actividad')
    await pg.select_option('select[name=serv]','S1'); await pg.click('text=Enviar factura'); await pg.wait_for_timeout(3000)
    ok(await cnt(pg,'text=Factura duplicada')==1,'REGN-013')
    await pg.click('text=Subir otra factura'); await pg.select_option('select[name=act]','A3'); await pg.select_option('select[name=serv]','S2')
    await pg.set_input_files('input[name=pdf]',{'name':'grande.pdf','mimeType':'application/pdf','buffer':b'0'*(11*1024*1024)})
    await pg.click('text=Enviar factura'); ok(await cnt(pg,'text=el máximo es 10 MB')==1,'RQNF-012: límite de 10 MB')
    await pg.set_input_files('input[name=pdf]',{'name':'ingredientes.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4'})
    await pg.click('text=Enviar factura'); await pg.wait_for_timeout(3000); ok(await cnt(pg,'text=Tiempo de extracción')==1,'factura subida con tiempo de extracción')
    # incidencias
    await pg.click('.side >> text=Incidencias'); await pg.click('text=+ Nueva incidencia'); await pg.fill('textarea[name=detalle]','corto'); await pg.click('button:has-text("Registrar incidencia")')
    ok(await cnt(pg,'text=al menos 10 caracteres')==1,'validación de incidencia')
    await pg.fill('textarea[name=detalle]','Un estudiante perdió su pasaporte durante la ruta de tapas.'); await pg.select_option('select[name=tipo]','ACCIDENTE'); await pg.select_option('select[name=impl]','estudiante|u4')
    await pg.click('button:has-text("Registrar incidencia")'); ok(await cnt(pg,'h3:has-text("INC-0004")')==1,'incidencia creada')
    await pg.click('text=Pasar a mediación'); await pg.click('text=Marcar como resuelta'); ok(await cnt(pg,'text=Describe la solución')==1,'solución obligatoria')
    await pg.fill('#inc-sol','Se acompañó al estudiante a la comisaría y al consulado.'); await pg.click('text=Marcar como resuelta')
    await pg.click('text=Cerrar y archivar'); ok(await cnt(pg,'.pill:has-text("Cerrada con histórico")')>=1,'ciclo de vida de la incidencia')
    await pg.screenshot(path=str(SHOTS/f'v2_05_inc.png'))
    # bandeja
    await pg.click('.side >> text=Bandeja de soporte'); ok(await cnt(pg,'.li:has-text("Anna")')==1,'conversación de Anna derivada')
    await pg.click('.li:has-text("Anna")'); await pg.fill('[data-form=reply] input','Hola Anna, te ayudo yo.'); await pg.click('[data-form=reply] button')
    ok(await cnt(pg,'.msg.vol:has-text("Hola Anna")')==1,'respuesta enviada')
    # social
    ok(await cnt(pg,'.side >> text=Redes sociales')==0,'la coordinadora no ve Redes sociales (RQNF-017)')
    await demo(pg,'Social media manager'); ok(await cnt(pg,'h2:has-text("Hola, Daniel")')==1,'rol social media manager')
    await pg.click('.side >> text=Redes sociales'); await pg.fill('textarea[name=texto]','Prueba'); await pg.fill('input[name=fecha]','2030-01-01T10:00'); await pg.click('button:has-text("Programar publicación")')
    ok(await cnt(pg,'tr:has-text("Prueba") >> text=Programada')==1,'publicación programada (estado)')
    await demo(pg,'Coordinadora')
    # log
    await pg.click('.side >> text=Registro de operaciones'); ok(await cnt(pg,'td:has-text("Registrar incidencia")')>=1,'RQNF-016: registro de operaciones')
    await pg.fill('[data-act=logq]','buddy'); ok(await cnt(pg,'tbody tr')>=1 and await cnt(pg,'td:has-text("Validar factura")')==0,'filtro del registro')
    await pg.screenshot(path=str(SHOTS/f'v2_06_log.png'))

    # --- Tesorero ---
    await demo(pg,'Tesorero'); await pg.click('.side >> text=Gestión de tesorería')
    await pg.click('tr:has-text("GH-0087") >> button:has-text("Revisar")'); await pg.screenshot(path=str(SHOTS/f'v2_07_ocr.png'))
    await pg.fill('input[name=cif]','F41555666'); await pg.fill('input[name=iva]','15'); await pg.click('text=Validar y registrar')
    ok(await cnt(pg,'text=El tipo de IVA debe ser')==1,'validación del IVA')
    await pg.fill('input[name=iva]','21'); await pg.click('text=Validar y registrar'); ok(await cnt(pg,'tr:has-text("GH-0087")')==0,'factura validada')
    async with pg.expect_download() as dl: await pg.click('text=Exportar registro')
    ok((await dl.value).suggested_filename=='registro_facturas.json','exportar facturas')

    # --- visitante: hazte partner ---
    await demo(pg,'Visitante'); await pg.click('nav.main >> text=Hazte partner'); await pg.click('text=Enviar solicitud')
    ok(await cnt(pg,'text=Rellena los campos marcados')==1 and await cnt(pg,'.inp.bad')>=3,'errores del formulario marcados')
    await pg.fill('input[name=nombre]','Heladería Prueba'); await pg.fill('input[name=cif]','B41222333'); await pg.fill('input[name=tel]','600111222'); await pg.fill('input[name=email]','a@b.es'); await pg.fill('input[name=descuento]','15')
    await pg.set_input_files('input[name=dosier]',{'name':'dosier.pdf','mimeType':'application/pdf','buffer':b'%PDF'}); await pg.check('input[name=rgpd]')
    await pg.click('text=Enviar solicitud'); ok(await cnt(pg,'text=Solicitud enviada')==1,'solicitud enviada')
    # --- gestora ---
    await demo(pg,'Gestora'); await pg.click('.side >> text=Gestión de patrocinios')
    await pg.click('.li:has-text("Heladería")'); await pg.click('button:has-text("Aprobar")'); await pg.click('text=Confirmar pago y activar')
    await pg.click('.li:has-text("Academia")'); await pg.click('text=Simular fin del plazo'); ok(await cnt(pg,'.li:has-text("Academia") >> text=Rechazada')==1,'REGN-011: rechazo automático')
    async with pg.expect_download() as dl: await pg.click('text=Exportar directorio')
    ok((await dl.value).suggested_filename=='directorio_partners.json','exportar partners')
    await pg.click('nav.main >> text=Partners'); ok(await cnt(pg,'h3:has-text("Heladería Prueba")')==1,'REGN-010: partner activo'); ok(await cnt(pg,'h3:has-text("Hostal")')==0,'partner caducado oculto')
    await pg.evaluate("S.route={name:'treasury'}; render()"); ok(await cnt(pg,'text=solo está disponible')==1,'RQNF-017')
    # --- Anna ve la respuesta ---
    await demo(pg,'Anna'); await pg.click('#neso-btn'); ok(await cnt(pg,'#nb >> text=Hola Anna, te ayudo yo')==1,'el estudiante ve la respuesta')
    # --- registro de un estudiante nuevo ---
    await demo(pg,'Visitante'); await pg.click('nav.main >> text=Iniciar sesión'); await pg.click('button.chip:has-text("Crear cuenta")')
    await pg.fill('input[name=nombre]','Test User'); await pg.fill('input[name=email]','anna@demo.es'); await pg.fill('input[name=pass]','123')
    await pg.click('text=Crear cuenta de estudiante'); ok(await cnt(pg,'text=Ya existe una cuenta')==1 and await cnt(pg,'text=al menos 8 caracteres')==1,'validación del registro')
    await pg.fill('input[name=email]','test@x.es'); await pg.fill('input[name=telefono]','612345678'); await pg.fill('input[name=edad]','21'); await pg.fill('input[name=documento]','X123'); await pg.fill('input[name=pais]','Grecia')
    await pg.check('input[value="Inglés"]'); await pg.fill('input[name=pass]','abcdefgh'); await pg.check('input[name=rgpd]'); await pg.click('text=Crear cuenta de estudiante')
    ok(await cnt(pg,'h2:has-text("Mi ESNCard")')==1,'registro completado')
    # --- trazabilidad ---
    await pg.click('#demo-btn'); await pg.check('#demo input[type=checkbox]'); await pg.click('#demo-btn'); await pg.click('nav.main >> text=Actividades'); await pg.screenshot(path=str(SHOTS/f'v2_08_trace.png'))
    await b.close()

  # --- anchos de pantalla ---
  async with async_playwright() as p:
    b=await p.chromium.launch(**EXE, args=['--no-sandbox'])
    for w in (1024,1280,1366,390):
      pg=await b.new_page(viewport={'width':w,'height':760}); await pg.route('**/fonts.*/**', lambda r: r.abort())
      pg.on('pageerror', lambda e: errs.append('pageerror: '+str(e)))
      await pg.goto(URL); await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.evaluate("loginAs('u1')")
      sw=await pg.evaluate("document.documentElement.scrollWidth"); ok(sw<=w,f'sin desplazamiento horizontal a {w}px (scrollWidth {sw})')
      await pg.evaluate("loginAs('v1')"); sw=await pg.evaluate("document.documentElement.scrollWidth"); ok(sw<=w,f'panel sin desplazamiento horizontal a {w}px ({sw})')
      await pg.screenshot(path=str(SHOTS/f'v2_w{w}.png'))
    await b.close()
  # --- persistencia: se cierra y se vuelve a abrir el navegador (mismo perfil) ---
  import tempfile, shutil
  prof=tempfile.mkdtemp()
  async with async_playwright() as p:
    ctx=await p.chromium.launch_persistent_context(prof, **EXE, args=['--no-sandbox'], viewport={'width':1280,'height':800})
    pg=ctx.pages[0] if ctx.pages else await ctx.new_page(); await pg.route('**/fonts.*/**', lambda r: r.abort())
    await pg.goto(URL); await pg.evaluate("loginAs('v1')"); await pg.click('.side >> text=Buddy system')
    await pg.fill('form[data-form=newbuddy] input[name=nombre]','Persistente Uno'); await pg.fill('form[data-form=newbuddy] input[name=email]','pers@demo.es')
    await pg.fill('form[data-form=newbuddy] input[name=telefono]','600200300'); await pg.fill('form[data-form=newbuddy] input[name=edad]','25')
    await pg.fill('form[data-form=newbuddy] input[name=documento]','87654321X'.replace('87654321X','27384950T')); await pg.check('form[data-form=newbuddy] input[value="Inglés"]')
    await pg.click('button:has-text("Dar de alta como buddy")'); ok(await cnt(pg,'.li:has-text("Persistente Uno")')==1,'buddy creado')
    await ctx.close()
    ctx=await p.chromium.launch_persistent_context(prof, **EXE, args=['--no-sandbox'], viewport={'width':1280,'height':800})
    pg=ctx.pages[0] if ctx.pages else await ctx.new_page(); await pg.route('**/fonts.*/**', lambda r: r.abort())
    await pg.goto(URL); await pg.evaluate("loginAs('v1')"); await pg.click('.side >> text=Buddy system')
    ok(await cnt(pg,'.li:has-text("Persistente Uno")')==1,'el buddy sigue ahí tras cerrar y reabrir el navegador')
    ok(await pg.evaluate("S.acts.some(a=>a.id==='A7') && !('day' in S)"),'sin reinicio diario de los datos')
    await ctx.close()
  shutil.rmtree(prof, ignore_errors=True)
  # --- REGCS-005: recordatorio 24 h antes de la actividad ---
  async with async_playwright() as p:
    b=await p.chromium.launch(**EXE, args=['--no-sandbox']); pg=await b.new_page(); await pg.route('**/fonts.*/**', lambda r: r.abort())
    pg.on('pageerror', lambda e: errs.append('pageerror: '+str(e)))
    await pg.goto(URL); await pg.evaluate("localStorage.clear()"); await pg.reload()
    await pg.evaluate("const a=S.acts.find(x=>x.id==='A1'); a.fecha=new Date(Date.now()+5*HOUR).toISOString(); S.insc.push({id:'IT1',userId:'u1',actId:'A1',fecha:new Date().toISOString(),estado:'CONFIRMADA',asistencia:false}); save(); loginAs('u1')")
    q="S.notifs.filter(x=>x.userId==='u1' && x.texto.es.startsWith('Recordatorio')).length"
    ok(await pg.evaluate(q)==1,'REGCS-005: aviso al estudiante 24 h antes de la actividad')
    await pg.evaluate("render(); render()"); await pg.reload()
    ok(await pg.evaluate(q)==1,'REGCS-005: el aviso se envía una sola vez (también tras recargar)')
    await pg.click('button.bell'); ok(await cnt(pg,'.modal >> text=Recordatorio')==1,'REGCS-005: aviso visible en las notificaciones')
    await b.close()
try:
  asyncio.run(main())
except Exception as e:
  print('EXCEPCIÓN:', str(e).split('\n')[0])
print('\n'.join(log)); print('TOTAL ✔', sum(1 for l in log if l.startswith('✔')), '/', len(log)); print('ERRORES JS:', errs or 'ninguno')
