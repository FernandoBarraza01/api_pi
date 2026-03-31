-- Este script se ejecuta al iniciar la BD.
-- Asegura la activación de la extensión PostGIS
CREATE EXTENSION IF NOT EXISTS postgis;
-- 1. INSTALACIÓN DE pg_cron (Necesario para programar tareas)
-- Si la imagen de PostGIS no la tiene disponible, puede que requiera
-- que se instale el paquete 'postgresql-XX-cron' en la imagen de la BD.
-- Pero probaremos primero con solo el CREATE EXTENSION.
CREATE EXTENSION IF NOT EXISTS pg_cron;

-----------------------------------------------------------------

-- 2. FUNCIÓN PARA INACTIVAR USUARIOS INACTIVOS
-- Inactiva a todos los usuarios que no han iniciado sesión en los
-- últimos 90 días (puedes ajustar el valor '90 days').

CREATE OR REPLACE FUNCTION baja_usuarios_inactivos()
RETURNS integer AS $$
DECLARE
    inactivos_count integer;
BEGIN
    -- La tabla de usuarios por defecto de Django es 'auth_user'
    UPDATE auth_user
    SET 
        is_active = FALSE
    WHERE 
        -- Condición 1: Excluye a los usuarios que nunca han hecho login
        last_login IS NOT NULL 
        AND 
        -- Condición 2: El último login fue hace más de 90 días
        last_login < NOW() - INTERVAL '90 days'
        AND
        -- Condición 3: Solo si el usuario está actualmente activo
        is_active = TRUE; 
    
    -- Obtiene el conteo de filas actualizadas
    GET DIAGNOSTICS inactivos_count = ROW_COUNT;
    
    RETURN inactivos_count;

END;
$$ LANGUAGE plpgsql;

-----------------------------------------------------------------

-- 3. PROGRAMACIÓN DE LA TAREA CON pg_cron
-- Programaremos la tarea para que se ejecute una vez a la semana:
-- Ejemplo: Lunes a las 4:00 AM.
-- Formato cron: 'min hora día_mes mes día_semana' (0=Domingo, 1=Lunes)

SELECT cron.schedule(
    'mantenimiento-baja-inactivos',  -- Nombre descriptivo del job
    '0 4 * * 1',                     -- Schedule: Lunes a las 4:00 AM
    'SELECT baja_usuarios_inactivos();' -- Comando SQL a ejecutar
);