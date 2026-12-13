-- EcoRAEE Cloud: esquema para PostgreSQL (el que se usa en AWS, en Amazon RDS).
-- Equivale a database/01_DDL.sql (SQL Server): mismas 33 tablas, mismas llaves y reglas CHECK.
-- Cambios de tipo: BIT -> BOOLEAN, DATETIME2 -> TIMESTAMP, VARCHAR(MAX) -> TEXT, IDENTITY -> GENERATED ... AS IDENTITY.
-- Las reglas de negocio (triggers), procedimientos y vistas están en 02_programables.sql.
-- Se ejecuta dentro de la base ya creada:  psql -h <endpoint> -U postgres -d ecoraee -f 01_esquema.sql

CREATE TABLE organizacion (
    id_organizacion VARCHAR(20) PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    tipo_organizacion VARCHAR(10) NOT NULL CHECK (tipo_organizacion IN ('Interna', 'Externa')),
    ubicacion VARCHAR(150) NULL
);

CREATE TABLE rol (
    id_rol VARCHAR(20) PRIMARY KEY,
    nombre_rol VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE usuario (
    id_usuario VARCHAR(20) PRIMARY KEY,
    id_organizacion VARCHAR(20) NOT NULL,
    id_rol VARCHAR(20) NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    correo_institucional VARCHAR(150) NOT NULL UNIQUE,
    hash_password VARCHAR(255) NOT NULL,
    activo BOOLEAN DEFAULT TRUE NOT NULL,
    FOREIGN KEY (id_organizacion) REFERENCES organizacion(id_organizacion),
    FOREIGN KEY (id_rol) REFERENCES rol(id_rol)
);

CREATE TABLE tipo_centro (
    id_tipo_centro VARCHAR(20) PRIMARY KEY,
    nombre_tipo VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE centro (
    id_centro VARCHAR(20) PRIMARY KEY,
    id_tipo_centro VARCHAR(20) NOT NULL,
    nombre_centro VARCHAR(100) NOT NULL UNIQUE,
    capacidad_unidades INT NOT NULL CHECK (capacidad_unidades > 0),
    capacidad_volumetrica_m3 DECIMAL(10,2) NOT NULL CHECK (capacidad_volumetrica_m3 > 0),
    -- Dato DERIVADO (= COUNT de dispositivos con id_centro_actual = este centro).
    -- Se guarda a propósito (desnormalización controlada) para que el CHECK de
    -- capacidad provoque el ROLLBACK de RN-06 y no haya que contar en cada operación.
    -- Se puede verificar con la vista vw_ocupacion_centro.
    ocupacion_actual_unidades INT DEFAULT 0 NOT NULL,
    FOREIGN KEY (id_tipo_centro) REFERENCES tipo_centro(id_tipo_centro),
    CONSTRAINT ck_centro_capacidad CHECK (ocupacion_actual_unidades BETWEEN 0 AND capacidad_unidades)
);

CREATE TABLE categoria (
    id_categoria VARCHAR(20) PRIMARY KEY,
    nombre_categoria VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE marca (
    id_marca VARCHAR(20) PRIMARY KEY,
    nombre_marca VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE categoria_marca (
    id_categoria VARCHAR(20) NOT NULL,
    id_marca VARCHAR(20) NOT NULL,
    PRIMARY KEY (id_categoria, id_marca),
    FOREIGN KEY (id_categoria) REFERENCES categoria(id_categoria),
    FOREIGN KEY (id_marca) REFERENCES marca(id_marca)
);

CREATE TABLE condicion (
    id_condicion VARCHAR(20) PRIMARY KEY,
    nombre_condicion VARCHAR(50) NOT NULL UNIQUE,
    descripcion VARCHAR(200) NULL
);

CREATE TABLE clasificacion (
    id_clasificacion VARCHAR(20) PRIMARY KEY,
    nombre_clasificacion VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE tipo_destino (
    id_tipo_destino VARCHAR(20) PRIMARY KEY,
    nombre_tipo VARCHAR(30) NOT NULL UNIQUE,
    estado_resultante VARCHAR(30) NOT NULL CHECK (
        estado_resultante IN ('Reacondicionamiento', 'Asignado', 'Reciclaje', 'Disposicion')
    )
);

CREATE TABLE compatibilidad_destino (
    id_clasificacion VARCHAR(20) NOT NULL,
    id_tipo_destino VARCHAR(20) NOT NULL,
    PRIMARY KEY (id_clasificacion, id_tipo_destino),
    FOREIGN KEY (id_clasificacion) REFERENCES clasificacion(id_clasificacion),
    FOREIGN KEY (id_tipo_destino) REFERENCES tipo_destino(id_tipo_destino)
);

-- Catálogo de estados del ciclo de vida del dispositivo (antes era un CHECK en dispositivo).
-- La aplicación lee los estados desde esta tabla.
CREATE TABLE estado_dispositivo (
    nombre_estado VARCHAR(30) PRIMARY KEY,
    orden INT NOT NULL UNIQUE CHECK (orden > 0),
    descripcion VARCHAR(200) NOT NULL,
    cierra_trazabilidad BOOLEAN DEFAULT FALSE NOT NULL
);

CREATE TABLE solicitud (
    id_solicitud VARCHAR(20) PRIMARY KEY,
    id_usuario_generador VARCHAR(20) NOT NULL,
    id_centro_destino VARCHAR(20) NOT NULL,
    fecha_solicitud TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    estado_solicitud VARCHAR(20) DEFAULT 'Pendiente' NOT NULL CHECK (
        estado_solicitud IN ('Pendiente', 'Recibida', 'Cancelada')
    ),
    modalidad VARCHAR(20) DEFAULT 'Entrega' NOT NULL CHECK (
        modalidad IN ('Entrega', 'Recoleccion')
    ),
    FOREIGN KEY (id_usuario_generador) REFERENCES usuario(id_usuario),
    FOREIGN KEY (id_centro_destino) REFERENCES centro(id_centro)
);

-- El lote ahora pertenece a una solicitud (una entrega puede venir en
-- uno o varios lotes) y deja de estar aislado.
CREATE TABLE lote (
    id_lote VARCHAR(20) PRIMARY KEY,
    id_solicitud VARCHAR(20) NOT NULL,
    codigo_lote VARCHAR(50) NOT NULL UNIQUE,
    fecha_creacion TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_solicitud) REFERENCES solicitud(id_solicitud)
);

-- Se quitó id_solicitud: la solicitud se obtiene del lote
-- (id_dispositivo -> id_lote -> id_solicitud era una dependencia transitiva,
-- viola 3FN). Por eso id_lote pasa a ser obligatorio: todo equipo llega en un lote.
-- Tampoco guarda el generador: se obtiene de lote -> solicitud.
-- peso_kg alimenta el modelo de flujo máximo en kg (RF-INT-04).
-- Se agregan los estados Asignado y Valorizado (ciclo del Apéndice A.4).
CREATE TABLE dispositivo (
    id_dispositivo VARCHAR(20) PRIMARY KEY,
    id_categoria VARCHAR(20) NOT NULL,
    id_marca VARCHAR(20) NOT NULL,
    id_lote VARCHAR(20) NOT NULL,
    -- Inventario: en qué centro está hoy, en qué ubicación y desde cuándo.
    id_centro_actual VARCHAR(20) NULL,
    ubicacion_centro VARCHAR(30) NULL,
    fecha_ingreso_centro TIMESTAMP NULL,
    numero_serie VARCHAR(100) NULL,
    modelo VARCHAR(100) NULL,
    codigo_qr VARCHAR(255) NOT NULL UNIQUE,
    peso_kg DECIMAL(8,2) NOT NULL CHECK (peso_kg > 0),
    estado_actual VARCHAR(30) DEFAULT 'Registrado' NOT NULL,
    fecha_registro TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_categoria) REFERENCES categoria(id_categoria),
    FOREIGN KEY (id_marca) REFERENCES marca(id_marca),
    FOREIGN KEY (id_categoria, id_marca) REFERENCES categoria_marca(id_categoria, id_marca),
    FOREIGN KEY (id_lote) REFERENCES lote(id_lote),
    FOREIGN KEY (id_centro_actual) REFERENCES centro(id_centro),
    FOREIGN KEY (estado_actual) REFERENCES estado_dispositivo(nombre_estado)
);
CREATE UNIQUE INDEX uq_dispositivo_serie ON dispositivo(numero_serie) WHERE numero_serie IS NOT NULL;

CREATE TABLE recoleccion (
    id_recoleccion VARCHAR(20) PRIMARY KEY,
    id_solicitud VARCHAR(20) NOT NULL UNIQUE,
    id_usuario_operador VARCHAR(20) NOT NULL,
    fecha_programada TIMESTAMP NOT NULL,
    fecha_realizada TIMESTAMP NULL,
    FOREIGN KEY (id_solicitud) REFERENCES solicitud(id_solicitud),
    FOREIGN KEY (id_usuario_operador) REFERENCES usuario(id_usuario)
);

CREATE TABLE recepcion (
    id_recepcion VARCHAR(20) PRIMARY KEY,
    id_solicitud VARCHAR(20) NOT NULL UNIQUE,
    id_usuario_operador VARCHAR(20) NOT NULL,
    fecha_recepcion TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    cantidad_recibida INT NOT NULL CHECK (cantidad_recibida > 0),
    observaciones VARCHAR(300) NULL,
    FOREIGN KEY (id_solicitud) REFERENCES solicitud(id_solicitud),
    FOREIGN KEY (id_usuario_operador) REFERENCES usuario(id_usuario)
);

-- Evaluación e historial
CREATE TABLE evaluacion (
    id_evaluacion VARCHAR(20) PRIMARY KEY,
    id_dispositivo VARCHAR(20) NOT NULL,
    id_usuario_tecnico VARCHAR(20) NOT NULL,
    id_condicion VARCHAR(20) NOT NULL,
    id_clasificacion VARCHAR(20) NOT NULL,   -- Cambio: FK al catálogo
    diagnostico TEXT NOT NULL,
    fecha_evaluacion TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_dispositivo) REFERENCES dispositivo(id_dispositivo),
    FOREIGN KEY (id_usuario_tecnico) REFERENCES usuario(id_usuario),
    FOREIGN KEY (id_condicion) REFERENCES condicion(id_condicion),
    FOREIGN KEY (id_clasificacion) REFERENCES clasificacion(id_clasificacion)
);

-- ENTIDAD DÉBIL de dispositivo: se identifica con (id_dispositivo + nro_cambio).
-- La llena automáticamente un trigger (RN-01).
CREATE TABLE historial (
    id_dispositivo VARCHAR(20) NOT NULL,
    nro_cambio INT NOT NULL,
    id_usuario_responsable VARCHAR(20) NOT NULL,
    estado_anterior VARCHAR(30) NULL,
    estado_nuevo VARCHAR(30) NOT NULL,
    fecha_cambio TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    PRIMARY KEY (id_dispositivo, nro_cambio),
    FOREIGN KEY (id_dispositivo) REFERENCES dispositivo(id_dispositivo),
    FOREIGN KEY (id_usuario_responsable) REFERENCES usuario(id_usuario)
);

-- Movimientos, destinos, transferencias
CREATE TABLE movimiento (
    id_movimiento VARCHAR(20) PRIMARY KEY,
    id_dispositivo VARCHAR(20) NOT NULL,
    id_centro_origen VARCHAR(20) NOT NULL,
    id_centro_destino VARCHAR(20) NOT NULL,
    id_usuario_coordinador VARCHAR(20) NOT NULL,
    fecha_salida TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    fecha_recepcion TIMESTAMP NULL,
    estado_movimiento VARCHAR(20) DEFAULT 'Abierto' NOT NULL CHECK (estado_movimiento IN ('Abierto', 'Cerrado')),
    CHECK (id_centro_origen <> id_centro_destino),
    CONSTRAINT ck_movimiento_fecha CHECK (estado_movimiento <> 'Cerrado' OR fecha_recepcion IS NOT NULL),
    FOREIGN KEY (id_dispositivo) REFERENCES dispositivo(id_dispositivo),
    FOREIGN KEY (id_centro_origen) REFERENCES centro(id_centro),
    FOREIGN KEY (id_centro_destino) REFERENCES centro(id_centro),
    FOREIGN KEY (id_usuario_coordinador) REFERENCES usuario(id_usuario)
);

-- Cambio: tipo de destino por FK; se agrega Reacondicionador.
CREATE TABLE destino (
    id_destino VARCHAR(20) PRIMARY KEY,
    id_tipo_destino VARCHAR(20) NOT NULL,
    id_organizacion VARCHAR(20) NULL,       -- organización externa que lo opera
    nombre_entidad VARCHAR(150) NOT NULL,
    ruc_identificacion VARCHAR(20) NOT NULL UNIQUE,
    certificacion_ambiental VARCHAR(100) NULL,
    FOREIGN KEY (id_tipo_destino) REFERENCES tipo_destino(id_tipo_destino),
    FOREIGN KEY (id_organizacion) REFERENCES organizacion(id_organizacion)
);

-- Cambio: se quitó UNIQUE de id_dispositivo: un equipo reutilizable tiene dos
-- transferencias (al reacondicionador y luego al beneficiario). El índice
-- filtrado de abajo impide que tenga dos transferencias ABIERTAS a la vez.
CREATE TABLE transferencia (
    id_transferencia VARCHAR(20) PRIMARY KEY,
    id_dispositivo VARCHAR(20) NOT NULL,
    id_destino VARCHAR(20) NOT NULL,
    id_usuario_coordinador VARCHAR(20) NOT NULL,
    fecha_transferencia TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    estado_cierre VARCHAR(20) DEFAULT 'Pendiente_Evidencia' NOT NULL CHECK (
        estado_cierre IN ('Pendiente_Evidencia', 'Cerrado')
    ),
    fecha_confirmacion_cierre TIMESTAMP NULL,
    -- RN-08: no se puede cerrar sin fecha de confirmación.
    CONSTRAINT ck_rn08_fecha CHECK (estado_cierre <> 'Cerrado' OR fecha_confirmacion_cierre IS NOT NULL),
    FOREIGN KEY (id_dispositivo) REFERENCES dispositivo(id_dispositivo),
    FOREIGN KEY (id_destino) REFERENCES destino(id_destino),
    FOREIGN KEY (id_usuario_coordinador) REFERENCES usuario(id_usuario)
);
CREATE UNIQUE INDEX uq_transferencia_abierta ON transferencia(id_dispositivo)
    WHERE estado_cierre = 'Pendiente_Evidencia';

CREATE TABLE tratamiento (
    id_tratamiento VARCHAR(20) PRIMARY KEY,
    id_transferencia VARCHAR(20) NOT NULL UNIQUE,
    id_usuario_responsable VARCHAR(20) NOT NULL,
    tipo_tratamiento VARCHAR(30) NOT NULL CHECK (
        tipo_tratamiento IN ('Reacondicionamiento', 'Reciclaje', 'Disposicion_controlada')
    ),
    resultado VARCHAR(300) NOT NULL,
    fecha_tratamiento TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_transferencia) REFERENCES transferencia(id_transferencia),
    FOREIGN KEY (id_usuario_responsable) REFERENCES usuario(id_usuario)
);

-- Cambio: quién la subió, cuándo y quién puede verla (RN-07).
CREATE TABLE evidencia (
    id_evidencia VARCHAR(20) PRIMARY KEY,
    id_transferencia VARCHAR(20) NULL,
    id_evaluacion VARCHAR(20) NULL,
    id_movimiento VARCHAR(20) NULL,
    id_usuario_carga VARCHAR(20) NOT NULL,
    url_s3 VARCHAR(500) NOT NULL,
    hash_sha256 CHAR(64) NOT NULL UNIQUE,
    tipo_documento VARCHAR(50) NOT NULL,
    nivel_acceso VARCHAR(20) DEFAULT 'Interno' NOT NULL CHECK (nivel_acceso IN ('Interno', 'Restringido')),
    fecha_carga TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_transferencia) REFERENCES transferencia(id_transferencia),
    FOREIGN KEY (id_evaluacion) REFERENCES evaluacion(id_evaluacion),
    FOREIGN KEY (id_movimiento) REFERENCES movimiento(id_movimiento),
    FOREIGN KEY (id_usuario_carga) REFERENCES usuario(id_usuario),
    -- Una evidencia respalda exactamente UNA operación.
    CONSTRAINT chk_evidencia_origen CHECK (
        (CASE WHEN id_transferencia IS NULL THEN 0 ELSE 1 END
       + CASE WHEN id_evaluacion   IS NULL THEN 0 ELSE 1 END
       + CASE WHEN id_movimiento   IS NULL THEN 0 ELSE 1 END) = 1
    )
);

-- Modelo de red (Matemática Discreta)
-- Cambio: tipo_nodo permite la super-fuente y el super-sumidero que necesita
-- Edmonds-Karp cuando hay varios centros de origen y varios destinos.
CREATE TABLE nodo (
    id_nodo VARCHAR(20) PRIMARY KEY,
    nombre_nodo VARCHAR(100) NOT NULL,
    tipo_nodo VARCHAR(10) NOT NULL CHECK (tipo_nodo IN ('CENTRO', 'DESTINO', 'FUENTE', 'SUMIDERO')),
    id_centro VARCHAR(20) NULL,
    id_destino VARCHAR(20) NULL,
    FOREIGN KEY (id_centro) REFERENCES centro(id_centro),
    FOREIGN KEY (id_destino) REFERENCES destino(id_destino),
    CONSTRAINT ck_nodo_tipo CHECK (
           (tipo_nodo = 'CENTRO'  AND id_centro IS NOT NULL AND id_destino IS NULL)
        OR (tipo_nodo = 'DESTINO' AND id_centro IS NULL AND id_destino IS NOT NULL)
        OR (tipo_nodo IN ('FUENTE', 'SUMIDERO') AND id_centro IS NULL AND id_destino IS NULL)
    )
);
CREATE UNIQUE INDEX uq_nodo_centro ON nodo(id_centro) WHERE id_centro IS NOT NULL;
CREATE UNIQUE INDEX uq_nodo_destino ON nodo(id_destino) WHERE id_destino IS NOT NULL;

CREATE TABLE escenario (
    id_escenario VARCHAR(20) PRIMARY KEY,
    nombre_escenario VARCHAR(100) NOT NULL,
    descripcion VARCHAR(300) NULL,
    periodo VARCHAR(30) NOT NULL,                 -- p. ej. 'semana', 'mes'
    fecha_creacion TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    id_nodo_fuente VARCHAR(20) NOT NULL,
    id_nodo_sumidero VARCHAR(20) NOT NULL,
    CHECK (id_nodo_fuente <> id_nodo_sumidero),
    FOREIGN KEY (id_nodo_fuente) REFERENCES nodo(id_nodo),
    FOREIGN KEY (id_nodo_sumidero) REFERENCES nodo(id_nodo)
);

-- ENTIDAD DÉBIL de escenario. Cambio: solo guarda la ENTRADA (capacidad);
-- los resultados del algoritmo van en resultado_arista.
CREATE TABLE arista (
    id_escenario VARCHAR(20) NOT NULL,
    nro_arista INT NOT NULL,
    id_nodo_origen VARCHAR(20) NOT NULL,
    id_nodo_destino VARCHAR(20) NOT NULL,
    capacidad_kg DECIMAL(10,2) NOT NULL CHECK (capacidad_kg > 0),
    PRIMARY KEY (id_escenario, nro_arista),
    CONSTRAINT uq_arista_par UNIQUE (id_escenario, id_nodo_origen, id_nodo_destino),
    CHECK (id_nodo_origen <> id_nodo_destino),
    FOREIGN KEY (id_escenario) REFERENCES escenario(id_escenario),
    FOREIGN KEY (id_nodo_origen) REFERENCES nodo(id_nodo),
    FOREIGN KEY (id_nodo_destino) REFERENCES nodo(id_nodo)
);

-- Cambio: ENTIDAD DÉBIL de escenario: cada ejecución se identifica con
-- (id_escenario + nro_ejecucion). Se guardan todas las ejecuciones.
CREATE TABLE resultado (
    id_escenario VARCHAR(20) NOT NULL,
    nro_ejecucion INT NOT NULL,
    algoritmo VARCHAR(30) DEFAULT 'Edmonds-Karp' NOT NULL,
    flujo_maximo_kg DECIMAL(12,2) NOT NULL CHECK (flujo_maximo_kg >= 0),
    fecha_ejecucion TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    PRIMARY KEY (id_escenario, nro_ejecucion),
    FOREIGN KEY (id_escenario) REFERENCES escenario(id_escenario)
);

-- ENTIDAD DÉBIL de resultado: flujo por arista y si la arista es parte
-- del corte mínimo. RN-05 (flujo <= capacidad) lo valida un trigger.
-- Cambio: id_escenario es parte de la clave (viene de resultado y de arista),
-- así ningún atributo depende de solo una parte de la clave (2FN) y las dos FK
-- garantizan que la arista sea del mismo escenario que la ejecución.
CREATE TABLE resultado_arista (
    id_escenario VARCHAR(20) NOT NULL,
    nro_ejecucion INT NOT NULL,
    nro_arista INT NOT NULL,
    flujo_kg DECIMAL(10,2) NOT NULL CHECK (flujo_kg >= 0),
    en_corte_minimo BOOLEAN DEFAULT FALSE NOT NULL,
    PRIMARY KEY (id_escenario, nro_ejecucion, nro_arista),
    FOREIGN KEY (id_escenario, nro_ejecucion) REFERENCES resultado(id_escenario, nro_ejecucion),
    FOREIGN KEY (id_escenario, nro_arista) REFERENCES arista(id_escenario, nro_arista)
);

-- Auditoría, alerta e indicador
CREATE TABLE auditoria (
    id_auditoria INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    tabla_afectada VARCHAR(50) NOT NULL,
    operacion VARCHAR(20) NOT NULL,
    detalle VARCHAR(300) NOT NULL,
    id_usuario VARCHAR(20) NULL,
    fecha TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

-- Indicadores por periodo (mes): datos DERIVADOS, los calcula un procedimiento.
CREATE TABLE indicador (
    id_indicador INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    codigo VARCHAR(40) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    unidad VARCHAR(20) NOT NULL CHECK (unidad IN ('kg', '%', 'unidades')),
    id_centro VARCHAR(20) NULL,
    periodo CHAR(7) NOT NULL,                  -- 'AAAA-MM'
    valor DECIMAL(12,2) NOT NULL,
    limite DECIMAL(12,2) NULL,
    fecha_calculo TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    UNIQUE (nombre, periodo, id_centro),
    FOREIGN KEY (id_centro) REFERENCES centro(id_centro)
);

CREATE TABLE alerta (
    id_alerta INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    id_centro VARCHAR(20) NOT NULL,
    id_indicador INT NULL,
    mensaje VARCHAR(300) NOT NULL,
    estado_alerta VARCHAR(20) DEFAULT 'Abierta' NOT NULL CHECK (estado_alerta IN ('Abierta', 'Atendida')),
    fecha TIMESTAMP DEFAULT LOCALTIMESTAMP NOT NULL,
    FOREIGN KEY (id_centro) REFERENCES centro(id_centro),
    FOREIGN KEY (id_indicador) REFERENCES indicador(id_indicador)
);
