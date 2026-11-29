# Comandos suportados

## Sistema e rede

- `status`, `status do raspi`, `temperatura do pi`
- `speed`, `sped`, `sped treste`, `qual a velocidade da net`
- `ping`, `dispositivos da rede`, `menu rede`
- `investigar 192.168.1.77`, `detalhes 192.168.1.77` ou o botão `Detalhes` do alerta
- estatísticas do AdGuard
- `bloquear 192.168.1.77` ou `bloquear youtube.com`, sempre com confirmação
- depois de um alerta recente, `bloquear ele` resolve apenas o dispositivo daquele alerta e ainda pede confirmação
- `renomear 192.168.1.77 para TV Sala`
- `ligar pc` quando `PC_MAC` estiver configurado

O speedtest mede a conexão vista pelo Raspberry Pi e fica limitado pela Ethernet de 100 Mbit/s do Pi 3B.

O dossiê de um dispositivo mostra histórico e atividade DNS verificáveis. Ele não chama um aparelho de invasor sem evidência, não identifica com certeza o modelo apenas pelo MAC e não apresenta consultas DNS como megabytes consumidos.

## Organização pessoal

- `relatório diário` mostra o boletim das 7h sob demanda, com testes de conexão de ontem, latência mediana e até três manchetes de tecnologia publicadas hoje.

O histórico de conexão começa após a atualização. O boletim conta testes sem resposta e sequências observadas pelo Pi. Intervalos sem coleta não comprovam queda. As manchetes usam o RSS configurado ou o feed do Tecnoblog quando `RSS_FEEDS` está vazio. Desative com `RSS_FEEDS_ENABLED=false`.

- `menu agenda`, `meus lembretes`
- criação, listagem e cancelamento de lembretes
- registro e resumo de hidratação

## Segurança

Frases ambíguas como `bluqear sit` não acionam bloqueio. Ações que alteram estado exigem verbo explícito, alvo válido e confirmação. A confirmação pode ser feita pelo botão ou por `confirmar`; ela expira em 15 minutos e sobrevive a reinícios do contêiner. Assuntos fora das skills recebem uma orientação curta com atalhos para Sistema, Rede, Agenda e Menu, sem resposta inventada.
