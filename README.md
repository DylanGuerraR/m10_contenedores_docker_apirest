# Sistema de Microservicios E-Commerce (Saga + CQRS)

Este proyecto implementa una arquitectura de microservicios para un sistema de e-commerce, demostrando patrones avanzados de diseño como **Saga (Orquestación)** y **CQRS (Command Query Responsibility Segregation)** utilizando Docker, FastAPI y PostgreSQL.

## Quick Start (Cómo ejecutar el proyecto)

Para levantar todo el entorno automáticamente, sigue estos pasos:

1.  **Requisitos**: Asegúrate de tener instalado [Docker](https://www.docker.com/) y [Docker Compose](https://docs.docker.com/compose/).
2.  **Ejecutar**: Abre una terminal en la raíz del proyecto y ejecuta:

```bash
docker-compose up --build
```

Esto levantará **9 contenedores**:
*   4 Microservicios (Almacén, Clientes, Pedidos, Reporting)
*   1 Orquestador
*   4 Bases de datos PostgreSQL independientes

### URLs de Acceso (Swagger UI)

Una vez levantado, puedes acceder a la documentación interactiva de cada servicio:

*   **Orquestador (Punto de entrada principal):** [http://localhost:1237/docs](http://localhost:1237/docs)
*   **Reporting (Consultas/Analytics):** [http://localhost:1238/docs](http://localhost:1238/docs)
*   **Clientes:** [http://localhost:1235/docs](http://localhost:1235/docs)
*   **Pedidos:** [http://localhost:1236/docs](http://localhost:1236/docs)
*   **Almacén:** [http://localhost:1234/docs](http://localhost:1234/docs)

---

## Estructura del Proyecto

El proyecto está organizado modularmente:

*   `microservicios/`
    *   `info_almacenes/`: **Servicio de Inventario**. Gestiona productos y stock. Base de datos propia (`db_almacen`).
    *   `info_clientes/`: **Servicio de Clientes**. Gestiona usuarios. Incluye enmascaramiento de emails. Base de datos propia (`db_clientes`).
    *   `info_pedidos/`: **Servicio de Pedidos**. Gestiona la creación de órdenes. Base de datos propia (`db_pedidos`).
    *   `orquestador/`: **Orquestador Central**. No tiene base de datos. Coordina las llamadas entre los otros servicios para completar transacciones complejas.
    *   `info_reporting/`: **Servicio de Reportes (Read Model)**. Implementa CQRS. Tiene una vista materializada (`db_reporting`) que se alimenta del orquestador mediante ETL.
    *   `variables_entorno/`: Archivos `.env` compartidos para configuración de bases de datos.
*   `docker-compose.yaml`: Define la orquestación de todos los contenedores, redes y volúmenes persistentes.

---

## Patrones de Arquitectura Implementados

### 1. Patrón Saga (Orquestación)
Utilizamos el patrón Saga para manejar transacciones distribuidas que abarcan múltiples microservicios.

*   **Problema**: Crear un pedido requiere verificar que el cliente exista, que el producto exista y que haya stock suficiente, antes de guardar el pedido.
*   **Solución**: El **Orquestador** (`microservicios/orquestador`) actúa como el director de la transacción.
    1.  Recibe la solicitud de compra (`POST /ordenes`).
    2.  Llama a **Clientes** para validar usuario.
    3.  Llama a **Almacén** para validar producto y stock.
    4.  Si todo es correcto, llama a **Pedidos** para crear la orden.
    5.  Si algo falla (ej. sin stock), el orquestador detiene el proceso y devuelve error (en una implementación completa, ejecutaría transacciones compensatorias).

### 2. CQRS (Command Query Responsibility Segregation)
Separamos las operaciones de **Escritura (Command)** de las de **Lectura (Query)** para optimizar el rendimiento y el desacoplamiento.

*   **Command (Escritura)**: Las transacciones ocurren en los microservicios operativos (`pedidos`, `clientes`, `almacen`) gestionados por el Orquestador.
*   **Query (Lectura)**: El servicio de **Reporting** (`info_reporting`) está dedicado exclusivamente a consultas y análisis.
    *   **Desacoplamiento**: Reporting **NO** se conecta a las bases de datos transaccionales (lo cual sería un antipatrón).
    *   **Sincronización**: Reporting consume datos consolidados del Orquestador (`GET /ordenes`) mediante un proceso ETL (`POST /etl/sync`).
    *   **Vista Materializada**: Guarda los datos en una tabla desnormalizada (`vista_pedidos`) optimizada para consultas rápidas (Top ventas, Mejores clientes) sin hacer JOINs costosos en tiempo real.

---

##  Ejemplo de Flujo de Prueba

1.  **Crear Datos**:
    *   Crear Cliente en `info_clientes`.
    *   Crear Producto en `info_almacenes`.
2.  **Transacción (Saga)**:
    *   Enviar `POST /ordenes` al **Orquestador**.
    *   El orquestador verifica todo y crea el pedido.
3.  **Sincronización (ETL)**:
    *   Ejecutar `POST /etl/sync` en **Reporting**.
4.  **Análisis (CQRS)**:
    *   Consultar `GET /reportes/ventas` en **Reporting** para ver estadísticas sin impactar a los servicios transaccionales.
