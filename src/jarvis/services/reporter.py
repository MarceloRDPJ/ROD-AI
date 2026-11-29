import logging
import asyncio
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from statistics import median
from urllib.parse import urlsplit
from jarvis.database.persistence import Persistence
from jarvis.config import Config
from jarvis.tools.rss_reader import read_feeds
from jarvis.core.telegram_safe import safe_send_message
from jarvis.core.utils import schedule_is_due

logger = logging.getLogger("services.reporter")

class ReporterService:
    DAILY_HOUR = 7
    DAILY_MINUTE = 0
    WEEKLY_WEEKDAY = 0  # segunda-feira
    WEEKLY_HOUR = 7
    WEEKLY_MINUTE = 5

    def __init__(self, application):
        self.app = application
        self.running = False
        self._last_report_date = None
        self._last_week_report = None

    async def start(self):
        if self.running:
            return
        self.running = True
        logger.info("ReporterService iniciado (relatorios automaticos)")

        while self.running:
            try:
                now = datetime.now(timezone.utc).astimezone(Config.TZ)
                await self._check_schedule(now)
            except Exception as e:
                logger.error(f"Erro no ReporterService: {e}")
            await asyncio.sleep(60)

    async def _check_schedule(self, now: datetime):
        today_str = now.strftime("%Y-%m-%d")

        if schedule_is_due(
            now,
            self.DAILY_HOUR,
            self.DAILY_MINUTE,
            period_key=today_str,
            last_fired=self._last_report_date,
        ):
            self._last_report_date = today_str
            await self._send_daily_report()

        if now.weekday() != self.WEEKLY_WEEKDAY:
            return

        week_str = now.strftime("%Y-W%V")
        if schedule_is_due(
            now,
            self.WEEKLY_HOUR,
            self.WEEKLY_MINUTE,
            period_key=week_str,
            last_fired=self._last_week_report,
        ):
            self._last_week_report = week_str
            await self._send_weekly_report()

    async def _send_daily_report(self):
        report = await self._build_daily_report()
        try:
            await safe_send_message(self.app.bot, Config.ALLOWED_USER_ID, report)
            logger.info("Relatorio diario enviado com sucesso")
        except Exception as e:
            logger.error(f"Falha ao enviar relatorio diario: {e}")

    async def _send_weekly_report(self):
        report = await self._build_weekly_report()
        try:
            await safe_send_message(self.app.bot, Config.ALLOWED_USER_ID, report)
            logger.info("Relatorio semanal enviado com sucesso")
        except Exception as e:
            logger.error(f"Falha ao enviar relatorio semanal: {e}")

    async def _build_daily_report(self) -> str:
        now = datetime.now(Config.TZ)
        start = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        network, news = await asyncio.gather(
            asyncio.to_thread(self._connection_summary, start, end),
            asyncio.to_thread(self._tech_headlines, now),
        )
        return f"☀️ Boletim ROD · {now:%d/%m}\n\n🌐 Conexão de ontem · {start:%d/%m}\n{network}\n\n📰 Tecnologia hoje\n{news}"

    @staticmethod
    def _connection_summary(start: datetime, end: datetime) -> str:
        samples = [
            row for row in Persistence.get_connectivity_samples(start, end)
            if isinstance(row.get("success"), bool)
        ]
        if not samples:
            return "Sem medições de conexão nesse dia."

        failures = 0
        periods = 0
        previous_failure = False
        previous_time = None
        latencies = []
        for sample in samples:
            measured_at = datetime.fromisoformat(sample["timestamp"])
            if not sample["success"]:
                failures += 1
                if not previous_failure or measured_at - previous_time > timedelta(minutes=2):
                    periods += 1
            elif isinstance(sample.get("latency_ms"), (int, float)):
                latencies.append(sample["latency_ms"])
            previous_failure = not sample["success"]
            previous_time = measured_at

        lines = [f"• {failures} de {len(samples)} testes sem resposta"]
        if failures:
            lines.append(f"• Sequências de falhas observadas: {periods}")
        if latencies:
            lines.append(f"• Latência mediana: {median(latencies):.0f} ms")
        first, last = (
            datetime.fromisoformat(row["timestamp"]).replace(tzinfo=timezone.utc).astimezone(Config.TZ)
            for row in (samples[0], samples[-1])
        )
        lines.append(f"• Registros entre {first:%H:%M} e {last:%H:%M}")
        return "\n".join(lines)

    @staticmethod
    def _tech_headlines(now: datetime) -> str:
        seen = set()
        lines = []
        for item in read_feeds(limit=20, fallback=("https://tecnoblog.net/feed/",)):
            try:
                try:
                    published = parsedate_to_datetime(item.published)
                except ValueError:
                    published = datetime.fromisoformat(item.published)
                if published.tzinfo is None or published.astimezone(Config.TZ).date() != now.date():
                    continue
                link = urlsplit(item.link)
            except (TypeError, ValueError, OverflowError):
                continue
            title = " ".join(item.title.split())
            if not title or link.scheme != "https" or not link.hostname or item.link in seen:
                continue
            seen.add(item.link)
            lines.append(f"• {title[:130]}\n  {item.link}")
            if len(lines) == 3:
                break
        return "\n\n".join(lines) or "Sem manchetes de hoje disponíveis."

    async def _build_weekly_report(self) -> str:
        tokens = Persistence.get_token_usage_today()
        unknown_7d = Persistence.get_unknown_queries_count(days=7)

        msg = "Relatorio Semanal — ROD do Cerrado\n\n"
        msg += f"Semana: {datetime.now(Config.TZ).strftime('%d/%m/%Y')}\n\n"
        msg += "IA local / gratuita\n"
        msg += f"* Chamadas hoje: {tokens['calls']}\n"
        msg += f"* Tokens hoje: {tokens['total']}\n"
        msg += f"* Custo hoje: ${tokens['cost']:.6f}\n\n"

        if unknown_7d > 0:
            msg += f"Melhoria continua: {unknown_7d} consultas nao reconhecidas nos ultimos 7 dias.\n"
            msg += "Me pergunte 'o que nao sabe' para ver a lista.\n\n"

        msg += "Estatisticas verificaveis:\n"
        msg += "* Relatorio gerado localmente\n"
        msg += "* Telegram exige internet para entregar mensagens\n"
        msg += "* Backup automatico: nao verificado por este relatorio\n"

        return msg

    def stop(self):
        self.running = False
        logger.info("ReporterService parado.")
