"""El ejemplo de la plantilla: cada usuario ve y toca solo sus notas.

Patron a copiar para lo que tenga la app de verdad:
- lo de otro usuario no existe para ti (404, no 403: no se dice que existe);
- borrado logico;
- el menu se comprueba tambien en el servidor (require_menu).
"""

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, require_menu
from app.core.time import utcnow
from app.models.nota import Nota
from app.schemas.nota import NotaIn, NotaOut

router = APIRouter(prefix="/notas", tags=["notas"], dependencies=[require_menu("notas")])


def _mia(db, nota_id: int, user) -> Nota:
    nota = db.get(Nota, nota_id)
    if nota is None or nota.user_id != user.id or nota.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nota no encontrada.")
    return nota


@router.get("", response_model=list[NotaOut])
def listar(current_user: CurrentUser, db: DbSession) -> list[NotaOut]:
    notas = db.scalars(
        select(Nota)
        .where(Nota.user_id == current_user.id, Nota.is_deleted.is_(False))
        .order_by(Nota.updated_at.desc(), Nota.id.desc())
    )
    return [NotaOut.model_validate(n) for n in notas]


@router.post("", response_model=NotaOut, status_code=status.HTTP_201_CREATED)
def crear(payload: NotaIn, current_user: CurrentUser, db: DbSession) -> NotaOut:
    nota = Nota(user_id=current_user.id, titulo=payload.titulo.strip(), texto=payload.texto)
    db.add(nota)
    db.commit()
    db.refresh(nota)
    return NotaOut.model_validate(nota)


@router.put("/{nota_id}", response_model=NotaOut)
def editar(nota_id: int, payload: NotaIn, current_user: CurrentUser, db: DbSession) -> NotaOut:
    nota = _mia(db, nota_id, current_user)
    nota.titulo = payload.titulo.strip()
    nota.texto = payload.texto
    nota.updated_at = utcnow()
    db.commit()
    db.refresh(nota)
    return NotaOut.model_validate(nota)


@router.delete("/{nota_id}", status_code=status.HTTP_204_NO_CONTENT)
def borrar(nota_id: int, current_user: CurrentUser, db: DbSession) -> Response:
    nota = _mia(db, nota_id, current_user)
    nota.is_deleted = True
    nota.updated_at = utcnow()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
