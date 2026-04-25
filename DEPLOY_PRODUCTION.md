# Dashboard Call Center - Guia de Deploy em Produção (Linux Debian)

## Problema Identificado
O processo estava morrendo ao carregar 4 meses de dados devido a **Out of Memory (OOM)**.

## Otimizações Implementadas

### 1. Processamento em Lotes (Batch Processing)
- Cursor MongoDB com `batchSize=1000` em vez de carregar tudo na memória
- Limite máximo de 50.000 registros por query
- Garbage collection a cada 1000 registros processados

### 2. Uso de Disco (allowDiskUse)
- MongoDB pode usar disco temporário para agregações grandes
- Evita estouro de memória RAM

### 3. Garbage Collection Explícito
- `gc.collect()` após processar lotes
- `gc.collect()` ao finalizar endpoints
- `gc.collect()` em caso de erro

## Como Usar em Produção

### Opção 1: Script Automatizado (Recomendado)

```bash
# Dar permissão de execução
chmod +x start_dashboard.sh stop_dashboard.sh

# Iniciar dashboard
./start_dashboard.sh

# Ver logs em tempo real
tail -f dashboard.log

# Parar dashboard
./stop_dashboard.sh
```

### Opção 2: Nohup Manual

```bash
# Iniciar
nohup python3 -u server.py > dashboard.log 2>&1 &

# Salvar PID
echo $! > dashboard.pid

# Ver logs
tail -f dashboard.log

# Parar
kill $(cat dashboard.pid)
```

### Opção 3: Systemd Service (Melhor para Produção)

Criar arquivo `/etc/systemd/system/dashboard-callcenter.service`:

```ini
[Unit]
Description=Dashboard Call Center
After=network.target mongodb.service

[Service]
Type=simple
User=seu_usuario
WorkingDirectory=/caminho/para/dash-cto
Environment="PYTHONUNBUFFERED=1"
Environment="PYTHONHASHSEED=0"
ExecStart=/usr/bin/python3 server.py
Restart=always
RestartSec=10
StandardOutput=append:/var/log/dashboard-callcenter.log
StandardError=append:/var/log/dashboard-callcenter-error.log

# Limites de recursos
MemoryMax=2G
MemoryHigh=1.5G
CPUQuota=200%

[Install]
WantedBy=multi-user.target
```

Ativar serviço:
```bash
sudo systemctl daemon-reload
sudo systemctl enable dashboard-callcenter
sudo systemctl start dashboard-callcenter
sudo systemctl status dashboard-callcenter

# Ver logs
sudo journalctl -u dashboard-callcenter -f
```

## Monitoramento de Memória

### Verificar uso de memória do processo:

```bash
# Encontrar PID
ps aux | grep server.py

# Monitorar memória
watch -n 1 'ps aux | grep server.py | grep -v grep'

# Ou usar htop
htop -p $(cat dashboard.pid)
```

### Verificar logs de OOM:

```bash
# Verificar se processo foi morto por OOM
dmesg | grep -i "killed process"

# Ver últimas mensagens do kernel
sudo journalctl -k | grep -i oom
```

## Ajustes de Memória

### Se ainda houver problemas de memória:

1. **Reduzir MAX_RESULTS** em `server.py`:
```python
MAX_RESULTS = 30000  # Reduzir de 50000
```

2. **Reduzir BATCH_SIZE**:
```python
BATCH_SIZE = 500  # Reduzir de 1000
```

3. **Adicionar índices no MongoDB**:
```javascript
// No MongoDB
db.atendimentos.createIndex({ "createdAt": 1 })
db.atendimentos.createIndex({ "id_atendente": 1 })
db.atendimentos.createIndex({ "setor": 1 })
db.voip_ligacoes.createIndex({ "createdAt": 1 })
```

4. **Aumentar swap do sistema**:
```bash
# Verificar swap atual
free -h

# Criar arquivo de swap de 4GB
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# Tornar permanente
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## Nginx Reverse Proxy (Recomendado)

Criar `/etc/nginx/sites-available/dashboard`:

```nginx
server {
    listen 80;
    server_name seu-dominio.com;

    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:8005;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # Timeouts para queries longas
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
}
```

Ativar:
```bash
sudo ln -s /etc/nginx/sites-available/dashboard /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Troubleshooting

### Processo morre sem erro:
```bash
# Verificar limites do sistema
ulimit -a

# Aumentar limite de arquivos abertos
ulimit -n 65536

# Verificar OOM killer
sudo dmesg | tail -50
```

### Queries muito lentas:
```bash
# Verificar índices do MongoDB
mongo
> use seu_database
> db.atendimentos.getIndexes()
```

### Alto uso de CPU:
```bash
# Limitar workers do Uvicorn
# Em server.py, linha final:
uvicorn.run(app, host="0.0.0.0", port=8005, workers=1)
```

## Checklist de Deploy

- [ ] Otimizações de memória aplicadas (cursor, batch, gc)
- [ ] Scripts de start/stop criados
- [ ] Índices MongoDB criados
- [ ] Swap configurado (se necessário)
- [ ] Systemd service configurado
- [ ] Nginx reverse proxy configurado
- [ ] Logs sendo monitorados
- [ ] Backup do banco de dados configurado
- [ ] Firewall configurado (porta 8005 ou 80)
- [ ] SSL/HTTPS configurado (Let's Encrypt)

## Comandos Úteis

```bash
# Ver processos Python
ps aux | grep python

# Matar todos processos do dashboard
pkill -f "python.*server.py"

# Ver portas em uso
netstat -tulpn | grep 8005

# Testar API
curl http://localhost:8005/health

# Monitorar logs em tempo real
tail -f dashboard.log

# Limpar logs antigos
> dashboard.log
```

## Contato e Suporte

Se o problema persistir após aplicar todas as otimizações:
1. Verifique a quantidade de RAM disponível no servidor
2. Considere aumentar a RAM do servidor
3. Implemente cache Redis para queries frequentes
4. Considere particionar dados por período (mensal)
