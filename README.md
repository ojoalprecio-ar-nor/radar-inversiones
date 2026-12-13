# Radar de Inversiones

Página propia, gratuita, que analiza acciones y ETFs que se compran como CEDEAR y las 10 criptomonedas más grandes (más Nexo):
valor justo (Graham + flujo de caja descontado), margen de seguridad, dividendos,
RSI, promedio de 200 días y objetivo de analistas. Corre sola todos los días hábiles
a las 10:07 (hora argentina, con dos horarios de respaldo) y te avisa por Telegram.

**Costo: US$ 0.** Usa GitHub Actions y GitHub Pages (gratis en repositorios públicos).

> Herramienta para uso personal, no asesoramiento financiero. Los datos de Yahoo Finance
> (vía yfinance) son solo para uso personal: no sirven para un producto que se venda.

---

## Puesta en marcha (unos 20 minutos, una sola vez)

### 1. Crear la cuenta de GitHub
1. Entrá a https://github.com/signup y creá tu cuenta con tu Gmail.
2. Elegí un nombre de usuario corto: va a aparecer en la dirección de tu página
   (`https://TUUSUARIO.github.io/radar-inversiones/`).

### 2. Crear el repositorio y subir los archivos
1. Arriba a la derecha: **+ → New repository**.
2. Nombre: `radar-inversiones`. Visibilidad: **Public**. No marques ninguna otra opción. **Create repository**.
3. En la pantalla siguiente, tocá el enlace **uploading an existing file**.
4. Descomprimí el zip en tu compu, abrí la carpeta `radar-inversiones` y **arrastrá todo su contenido**
   (incluida la carpeta `.github`) a la ventana de GitHub. Si no ves `.github`, en el Explorador de Windows
   activá **Vista → Mostrar → Elementos ocultos**.
5. Abajo, **Commit changes**.

> Si la carpeta `.github` no se sube, creala a mano: **Add file → Create new file**, escribí como nombre
> `.github/workflows/radar.yml`, pegá el contenido de ese archivo y **Commit changes**.

### 3. Crear tu bot de Telegram
1. En Telegram, buscá **@BotFather** → `/newbot` → poné un nombre (por ejemplo "Mi Radar") y un usuario que termine en `bot`.
2. BotFather te da un **token** (algo como `123456:ABC-...`). Guardalo.
3. Buscá tu bot nuevo y mandale cualquier mensaje (por ejemplo "hola"). Sin esto, el bot no te puede escribir.
4. Buscá **@userinfobot**, mandale un mensaje y copiá el número **Id**: es tu `chat id`.

### 4. Cargar los datos privados en GitHub (Secrets)
En tu repositorio: **Settings → Secrets and variables → Actions → New repository secret**. Creá:

| Nombre | Valor |
|---|---|
| `TELEGRAM_TOKEN` | el token de BotFather |
| `TELEGRAM_CHAT_ID` | tu Id de @userinfobot |
| `CARTERA_JSON` | (opcional) tu cartera, ver abajo |

Los secrets son privados aunque el repositorio sea público. **Tu cartera nunca se publica en la página**:
solo se usa para las alertas de rebalanceo y aporte que te llegan por Telegram.

### 5. Activar la página
**Settings → Pages → Build and deployment**: Source **Deploy from a branch**, Branch **main**, carpeta **/docs** → **Save**.

### 6. Primera corrida
**Actions** → si pide, **I understand my workflows, go ahead and enable them** → **Radar diario** → **Run workflow**.
En 2 o 3 minutos se generan los datos y tu página queda en `https://TUUSUARIO.github.io/radar-inversiones/`.
Guardala en la pantalla de inicio del celular.

---

## Tu cartera (secret `CARTERA_JSON`)

```json
{
  "aporte": 400,
  "mix": {"global": 30, "div": 20, "bonusd": 25, "cer": 5, "oro": 10, "btc": 5, "liq": 5},
  "pos": [
    {"tk": "SPY",  "clase": "global", "cant": 60, "ratio": 20},
    {"tk": "KO",   "clase": "div",    "cant": 40, "ratio": 5},
    {"tk": "GD30", "clase": "bonusd", "valor_usd": 1300},
    {"tk": "USD",  "clase": "liq",    "valor_usd": 300}
  ]
}
```

- `cant`: cantidad de CEDEARs. `ratio`: CEDEARs por acción (confirmalo en tu broker).
- Para bonos o lo que el radar no sigue, usá `valor_usd` con el valor en dólares.
- `aporte`: dólares por mes. `mix`: tu objetivo en %, tiene que sumar 100.

Alertas que genera: **aporte del mes** (primer día hábil), **rebalanceo** si una clase se pasa más de 5 puntos
del objetivo y **posición grande** si algo supera el 8 % (los lunes).

## Agregar o sacar acciones
Editá `config.json` en GitHub (ícono del lápiz) y sumá una línea en `activos`:
`{"tk": "MSFT", "clase": "div", "ratio": 30}`. Si no sabés el ratio, poné `null`.
Las reglas (margen mínimo, RSI, puntos de rebalanceo) también están ahí.

**Ratios:** los de PG (15), ABBV (10) y TXN (5) salen de un listado publicado en agosto de 2026.
Los demás están en `null` hasta que los confirmes en tu broker o en BYMA.

## Cripto
El top 10 por capitalización se arma solo cada día con CoinGecko (sin stablecoins ni versiones envueltas).
Para sumar otra moneda, agregá su id de CoinGecko en `config.json` → `cripto.extra` (ya está `nexo`).
Semáforo: **Acumulación** (al menos 2 de: múltiplo de Mayer menor a 1, cerca del promedio de 200 semanas,
RSI menor a 40, más de 50 % debajo del máximo), **Euforia** (Mayer mayor a 2,4 o RSI mayor a 80) o **Neutral**.
En `CARTERA_JSON` las cripto se cargan con su símbolo y la cantidad de monedas: `{"tk": "BTC", "clase": "btc", "cant": 0.05}`.

## Resumen por email y Premium (`docs/sitio.js`)
La página **Avisos por email** (`#premium`) ofrece el resumen diario gratis por email y la lista de espera de Premium.
Los anotados se guardan en la tabla `lista_espera` de Supabase. Premium todavía no cobra nada.

- `listaEspera`: ponelo en `true` después de crear la tabla de abajo. En `false` el formulario se ve pero no envía.

Para activarlo, en Supabase (el mismo proyecto de Mis Finanzas) → **SQL Editor** → pegá y ejecutá:

```sql
create table public.lista_espera (
  id bigint generated always as identity primary key,
  creado timestamptz not null default now(),
  email text not null check (char_length(email) between 5 and 200),
  sigue text check (char_length(sigue) <= 300),
  resumen boolean not null default true,
  premium boolean not null default false
);
alter table public.lista_espera enable row level security;
create policy "anotarse" on public.lista_espera for insert to anon, authenticated with check (true);
grant insert on public.lista_espera to anon, authenticated;
```

Los anotados se ven en **Table Editor → lista_espera** (`resumen` = quiere el resumen gratis, `premium` = quiere el aviso de Premium).
Nadie puede leerlos desde la página: solo anotarse.

### Envío del resumen por email (`radar/resumen_email.py`)
Después de cada corrida del radar se arma el resumen del día con datos públicos (nunca tu cartera):
lo que entró y salió de zona de oportunidad, las 5 mejores oportunidades, cripto y el ánimo del mercado.
Se publica en `docs/resumen/` (versión web) y, si está activado, se manda por email con
[Brevo](https://www.brevo.com/) (plan gratis: hasta 300 mails por día). Cada email trae un enlace para darse de baja
que funciona solo (página `docs/baja/`).

**1. Baja (una sola vez).** En Supabase → **SQL Editor** pegá y ejecutá:

```sql
alter table public.lista_espera add column if not exists token_baja uuid not null default gen_random_uuid();
alter table public.lista_espera add column if not exists baja timestamptz;
create unique index if not exists lista_espera_token_baja_idx on public.lista_espera (token_baja);
grant select on public.lista_espera to service_role;

create or replace function public.dar_de_baja(t uuid)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  correo text;
begin
  select lower(email) into correo from public.lista_espera where token_baja = t;
  if correo is null then
    return false;
  end if;
  update public.lista_espera
     set resumen = false, baja = coalesce(baja, now())
   where lower(email) = correo;
  return true;
end;
$$;
revoke execute on function public.dar_de_baja(uuid) from public, anon, authenticated;
grant execute on function public.dar_de_baja(uuid) to anon, authenticated;
```

La función solo da de baja a quien tenga el enlace de su propio email; no deja leer la lista.
Si alguien se da de baja y después se anota de nuevo, vuelve a recibirlo.

**2. Brevo.** Creá la cuenta gratis y, en **Senders**, agregá y verificá el email que va a figurar como remitente
(conviene uno creado para Valora, sin tu nombre). Sin dominio propio, Brevo cambia el dominio del remitente por uno suyo;
el nombre que se ve es "Valora". En **SMTP & API → API Keys** generá una clave.

**3. Secrets en GitHub** (Settings → Secrets and variables → Actions):

| Nombre | Valor |
|---|---|
| `BREVO_API_KEY` | la clave de API de Brevo |
| `RESUMEN_REMITENTE` | el email verificado en Brevo |
| `SUPABASE_SECRET_KEY` | Supabase → Project Settings → API Keys → clave secreta (`sb_secret_...`, o la `service_role`). Solo vive acá, nunca en la página. |
| `RESUMEN_PRUEBA` | tu email, para recibir los ejemplos |

**4. Prueba.** Actions → **Resumen por email (prueba)** → **Run workflow**: te llega un ejemplo solo a `RESUMEN_PRUEBA`.

**5. Activar.** En `config.json` → `resumen_email.enviar_a_lista` en `true`. Desde la próxima corrida del radar
se manda a los anotados con `resumen` en `true`, una vez por día (queda registrado en `radar/resumen_enviado.json`).
Se saltean direcciones de prueba como `@example.com`. Sin los secrets, el paso no manda nada y lo dice en el log.

## Criterio de oportunidad
Con `reglas.exigir_margen` en `true` (en `config.json`), una acción es **oportunidad** si cotiza `margen_min` % o más
debajo de su valor justo y suma al menos otra señal (RSI bajo, dividendo arriba de su promedio, precio bajo el promedio
de 200 días). Sin valor justo, necesita `min_condiciones_sin_valor` señales. En `false` vuelve la regla anterior
(2 señales cualesquiera).

## Privacidad de Mis Finanzas (tabla docs)

Cada persona guarda sus datos en la tabla `docs` de Supabase, en filas con su `user_id`. La app pide
esas filas sin filtrar, así que lo que impide ver datos ajenos es la seguridad por filas (RLS) de esa tabla.
Comprobado el 12/12/2026: sin iniciar sesión, la tabla no deja leer nada ("permission denied").

Para asegurar que cada cuenta vea solo lo suyo, en Supabase → **SQL Editor** pegá y ejecutá:

```sql
alter table public.docs enable row level security;
drop policy if exists "solo_lo_mio" on public.docs;
create policy "solo_lo_mio" on public.docs for all to authenticated
  using (auth.uid() = user_id) with check (auth.uid() = user_id);
```

Después entrá a **Authentication → Policies → docs** y fijate que quede solo esa política.
Si hay otra que diga `true` (por ejemplo "Enable read access for all users"), borrala: las políticas se suman
y una abierta deja ver todo.

## Vigía
En cuentas nuevas GitHub a veces no dispara los horarios programados. El workflow **Vigía del radar** queda despierto,
lanza el radar los días hábiles a las 10:07 si todavía no corrió y se relanza solo. En un repositorio público no consume minutos pagos.

## Si algo falla
- GitHub te manda un **mail** cuando una corrida falla, y el bot te avisa si no pudo leer más de la mitad de los activos.
- Si un dato falla o es absurdo, la página muestra el anterior marcado como "dato de una lectura anterior".
- Si yfinance deja de andar por cambios de Yahoo, suele alcanzar con esperar unos días: el workflow instala siempre la última versión.
