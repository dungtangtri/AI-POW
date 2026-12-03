package com.finhealth.airbac.repository;

import com.finhealth.airbac.entity.RevocationEventEntity;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface RevocationEventRepository extends JpaRepository<RevocationEventEntity, Long> {
    List<RevocationEventEntity> findAllByOrderByCreatedAtDescIdDesc();
}
