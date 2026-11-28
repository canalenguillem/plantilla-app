# Puertos y subredes

En 75enguillem hay muchos proyectos: cada app publica **un solo puerto**
(`APP_PORT`, el del frontend) y tiene **su propia subred** de Docker
(`APP_SUBNET`, `10.213.X.0/24`), porque Docker ha agotado sus rangos automaticos.

`scripts/nueva-app.sh` elige los dos solo:
- puerto: el primero libre entre 8100 y 8999 que no este escuchando (`ss -ltn`)
  ni aparezca en ningun `*PORT=` de `~/code/*/.env`;
- subred: la primera `10.213.X.0/24` que no use ninguna red de Docker ni ningun
  `.env`/`docker-compose*.yml` de `~/code`.

Para verlo a mano:

```sh
ss -ltn | awk '{print $4}' | grep -oE '[0-9]+$' | sort -un
docker network ls -q | xargs docker network inspect --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}}{{end}}'
```
